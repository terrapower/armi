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
from unittest import TestCase

from armi.bookkeeping.db import Database
from armi.bookkeeping.db.database import Statepoint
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

    def test_simple(self):
        results = collectAcrossStates(self.DBF, getKeff)
        self.assertEqual(len(results), 2)
        c0n0 = Statepoint(0, 0)
        c0n1 = Statepoint(0, 1)
        self.assertIn(c0n0, results)
        self.assertIn(c0n1, results)
        self.assertEqual(results[c0n0], 1.01)
        self.assertEqual(results[c0n1], 0.99)

    def test_filter(self):
        """Test we can filter out states given a function."""
        justBOC = collectAcrossStates(self.DBF, getKeff, stateFilter=lambda sp: sp.node == 0)
        self.assertEqual(len(justBOC), 1)
        self.assertIn(Statepoint(0, 0), justBOC)
