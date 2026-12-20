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
"""Tests for the serial and parallel (MPI) test decorators in armi.testing."""

import sys
import unittest
from unittest.mock import patch

from armi import context, testing
from armi.testing import parallelTest, serialTest


def _buildSampleTestClass(decorator, decorateClass=False):
    """Build a TestCase class with a single trivial test, wrapped in the given decorator."""

    class SampleTest(unittest.TestCase):
        def test_sample(self):
            pass

    if decorateClass:
        return decorator(SampleTest)

    SampleTest.test_sample = decorator(SampleTest.test_sample)
    return SampleTest


def _runSampleTest(testClass):
    """Run the single test in the given TestCase class and return the unittest result."""
    result = unittest.TestResult()
    testClass("test_sample").run(result)
    return result


def _markerNames(testItem):
    """Return the names of the pytest markers applied to a test function or class."""
    return [mark.name for mark in getattr(testItem, "pytestmark", [])]


class TestMpiDecorators(unittest.TestCase):
    """Tests for parallelTest and serialTest, simulating serial and MPI runs by patching the MPI context."""

    def _decorateUnder(self, decorator, mpiSize, mpiExe="mpiexec", decorateClass=False):
        """Decorate a sample test as if ARMI were running on ``mpiSize`` processes, with ``mpiExe`` on the PATH."""
        with (
            patch.object(context, "MPI_SIZE", mpiSize),
            patch.object(testing, "_getMpiExecutable", return_value=mpiExe),
        ):
            return _buildSampleTestClass(decorator, decorateClass)

    def assertSkipped(self, result, reason):
        self.assertEqual(result.testsRun, 1)
        self.assertEqual(len(result.skipped), 1)
        self.assertEqual(result.skipped[0][1], reason)

    def assertRanAndPassed(self, result):
        self.assertEqual(result.testsRun, 1)
        self.assertEqual(result.skipped, [])
        self.assertTrue(result.wasSuccessful())

    def test_parallelTestSkipsInSerial(self):
        testClass = self._decorateUnder(parallelTest, mpiSize=1)
        self.assertSkipped(_runSampleTest(testClass), "Parallel test only")

    def test_parallelTestSkipsWithoutMpiLauncher(self):
        testClass = self._decorateUnder(parallelTest, mpiSize=2, mpiExe=None)
        self.assertSkipped(_runSampleTest(testClass), "Parallel test only")

    def test_parallelTestRunsUnderMpi(self):
        testClass = self._decorateUnder(parallelTest, mpiSize=2)
        self.assertRanAndPassed(_runSampleTest(testClass))

    def test_serialTestRunsInSerial(self):
        testClass = self._decorateUnder(serialTest, mpiSize=1)
        self.assertRanAndPassed(_runSampleTest(testClass))

    def test_serialTestSkipsUnderMpi(self):
        testClass = self._decorateUnder(serialTest, mpiSize=2)
        self.assertSkipped(_runSampleTest(testClass), "Serial test only")

    def test_parallelTestAddsMpiMarker(self):
        """The marker is added whether or not the test is skipped, so ``pytest -m`` selects the same tests anywhere."""
        for mpiSize in (1, 2):
            with self.subTest(mpiSize=mpiSize):
                testClass = self._decorateUnder(parallelTest, mpiSize=mpiSize)
                self.assertEqual(_markerNames(testClass.test_sample), ["mpi"])

    def test_serialTestAddsNoMarker(self):
        testClass = self._decorateUnder(serialTest, mpiSize=1)
        self.assertEqual(_markerNames(testClass.test_sample), [])

    def test_mpiMarkerSurvivesMockPatch(self):
        """``@patch`` stacked on top of ``@parallelTest`` must keep both the skip and the marker."""

        def addPatch(testFunc):
            return patch("armi.context.MPI_RANK", 0)(parallelTest(testFunc))

        testClass = self._decorateUnder(addPatch, mpiSize=1)
        self.assertEqual(_markerNames(testClass.test_sample), ["mpi"])
        self.assertSkipped(_runSampleTest(testClass), "Parallel test only")

    def test_parallelTestOnClass(self):
        serialClass = self._decorateUnder(parallelTest, mpiSize=1, decorateClass=True)
        self.assertEqual(_markerNames(serialClass), ["mpi"])
        self.assertSkipped(_runSampleTest(serialClass), "Parallel test only")

        mpiClass = self._decorateUnder(parallelTest, mpiSize=2, decorateClass=True)
        self.assertRanAndPassed(_runSampleTest(mpiClass))

    def test_serialTestOnClass(self):
        serialClass = self._decorateUnder(serialTest, mpiSize=1, decorateClass=True)
        self.assertRanAndPassed(_runSampleTest(serialClass))

        mpiClass = self._decorateUnder(serialTest, mpiSize=2, decorateClass=True)
        self.assertSkipped(_runSampleTest(mpiClass), "Serial test only")

    def test_parallelTestWithoutPytest(self):
        """The decorator must still skip correctly when pytest (only a test dependency) is not installed."""
        with patch.dict(sys.modules, {"pytest": None}):
            testClass = self._decorateUnder(parallelTest, mpiSize=1)

        self.assertEqual(_markerNames(testClass.test_sample), [])
        self.assertSkipped(_runSampleTest(testClass), "Parallel test only")


class TestGetMpiExecutable(unittest.TestCase):
    def _findWith(self, installed):
        """Look up the MPI launcher as if only the executables in ``installed`` were on the PATH."""
        with patch("armi.testing.shutil.which", side_effect=lambda exe: f"/bin/{exe}" if exe in installed else None):
            return testing._getMpiExecutable()

    def test_findsMpiexec(self):
        self.assertEqual(self._findWith({"mpiexec"}), "mpiexec")

    def test_prefersWindowsLauncher(self):
        self.assertEqual(self._findWith({"mpiexec.exe", "mpiexec"}), "mpiexec.exe")

    def test_noMpiInstalled(self):
        self.assertIsNone(self._findWith(set()))
