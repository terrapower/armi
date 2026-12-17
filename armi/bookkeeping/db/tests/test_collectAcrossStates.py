# Copyright 2026 TerraPower, LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Tests for the ability to process reactor states in parallel."""

import pathlib
from unittest import TestCase, skipIf
from unittest.mock import patch

from armi import context
from armi.bookkeeping.db import Database
from armi.bookkeeping.db.utils import collectAcrossStates
from armi.testing import loadTestReactor
from armi.utils.directoryChangers import TemporaryDirectoryChanger


def getKeff(r):
    """Simple processing function.

    We need it to be importable by each of the worker processes so it can't
    be a lambda nor live inside a test function.
    """
    return r.core.p.keff


class MultiProcDBTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.__td = TemporaryDirectoryChanger()
        cls.DBF = pathlib.Path(cls.__td.destination) / "testing_db_mproc.h5"
        cls.DBF.parent.mkdir()
        cls.__td.open()
        # Don't cache because we're going to modify parameters
        o, r = loadTestReactor(useCache=False)

        with Database(cls.DBF, "w") as db:
            db.writeInputsToDB(o.cs)
            # Need to export two sets of state data to the reactor
            r.core.p.keff = 1.01
            r.p.cycle = 0
            r.p.timeNode = 0
            db.writeToDB(r)
            r.p.cycle = 0
            r.p.timeNode = 1
            r.core.p.keff = 0.99
            db.writeToDB(r)

        return super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        cls.__td.close()

    @skipIf(context.MPI_SIZE > 1, "Running in MPI changes what states are returned.")
    def test_simple(self):
        """Test a very simple distribution."""
        results = collectAcrossStates(self.DBF, getKeff)
        self.assertEqual(len(results), 2)
        self.assertIn((0, 0), results)
        self.assertIn((0, 1), results)
        self.assertEqual(results[0, 0], 1.01)
        self.assertEqual(results[0, 1], 0.99)

    def test_mockedMPICollect(self):
        """Ensure each worker collects a unique set of states.

        Use mocking for lighter, faster testing in place of really running MPI.
        """
        with patch.object(context, "MPI_SIZE", 2):
            # main worker
            with patch.object(context, "MPI_RANK", 0):
                fromWorker0 = collectAcrossStates(self.DBF, getKeff)
            self.assertEqual(len(fromWorker0), 1)
            # second worker
            with patch.object(context, "MPI_RANK", 1):
                fromWorker1 = collectAcrossStates(self.DBF, getKeff)
            self.assertEqual(len(fromWorker1), 1)
        # Non-overlapping states
        intersection = fromWorker0.keys() & fromWorker1.keys()
        self.assertFalse(intersection, msg="Expected different states for each worker")
        # But we got them all
        allStates = fromWorker0.keys() | fromWorker1.keys()
        with Database(self.DBF) as db:
            expectedStates = set(db.genTimeSteps())
        self.assertEqual(allStates, expectedStates)

    def test_mpiCollectIncompleteStates(self):
        """Test running with more workers than states to process.

        This test should have a small number of statepoints. Let's pretend we have many more MPI workers.
        """
        with patch.object(context, "MPI_SIZE", 100), patch.object(context, "MPI_RANK", 99):
            shouldBeEmpty = collectAcrossStates(self.DBF, getKeff)
        self.assertFalse(shouldBeEmpty)

    @skipIf(context.MPI_SIZE <= 1, "Parallel test only")
    def test_mpiCollect(self):
        myResults = collectAcrossStates(self.DBF, getKeff)
        statesByRank = {context.MPI_RANK: set(myResults)}
        statesByRank = context.MPI_COMM.bcast(statesByRank)

        self.assertSetEqual(set(statesByRank), set(range(context.MPI_SIZE)))

        # Exit early for the non-root worker. The bcast has put all the information from all workers on the main worker.
        if context.MPI_RANK > 0:
            return

        with Database(self.DBF) as db:
            expectedStates = set(db.genTimeSteps())

        notYetSeen = expectedStates.copy()
        foundStates: set[tuple] = set()
        for rank, states in statesByRank.items():
            # we have not found these states in any other rank
            self.assertFalse(foundStates.intersection(states), msg=f"{rank} {states} {foundStates}")
            # We expected to find these states in the remaining pool
            self.assertTrue(notYetSeen.intersection(states), msg=f"{rank} {states} {expectedStates}")
            # Remove these from the pool of expected states
            notYetSeen ^= states

        # We have seen all the states
        self.assertFalse(notYetSeen)
        self.assertSetEqual(expectedStates, foundStates)
