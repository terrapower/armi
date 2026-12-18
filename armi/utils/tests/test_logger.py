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
"""Tests for the logging aware executor."""

import logging
import os
import random
import re
import time
from concurrent.futures import as_completed
from unittest import TestCase
from unittest.mock import patch

from armi import runLog
from armi.utils.logAwareProcessPool import LogAwareProcessPoolExecutor


def _workProxy():
    """Simple example of a worker process doing work.

    **NOTE** Any changes to the logging structure/pattern/syntax of these statements will
    have consequences to the test function below.
    """
    myProcess = os.getpid()
    key = f"magic={myProcess}"
    runLog.info(f"{key} START")
    time.sleep(random.random())
    runLog.warning(f"Unique warning from {myProcess}")
    runLog.warning("Common warning", single=True)
    runLog.info(f"{key} END")
    return myProcess


class LogAwareExeTests(TestCase):
    """Test the ability to collect and order logs across concurrent processes."""

    def test_disentangle(self):
        """Show logs emitted by adjacent processes.

        Makes the following assertions on the logs:

        1. Logs are grouped together by worker process.
        2. Warnings are populated in the warning report.
        3. Items with ``single=True`` only show up once.
        """
        nTasks = 4
        # We cannot use BufferLog here because of a fundamental difference
        # in how these classses intercept logs. The BufferLog patches the entire runLog.LOG
        # infrastructure, taking responsibility for crafting, formatting, filtering,
        # and emitting (handling) the log messages. It overwrites e.g., runLog.info via
        # patching runLog.LOG.log with BufferLog.log
        # The LogAwareProcessPoolExecutor patches the handling of the messages, e.g., logger.handle
        # which follows the normal runLog.LOG.logger workflow during runtime, **but not**
        # the workflow imposed by BufferLog.
        # Shortly: BufferLog patches runLog.LOG,
        #         LogAwareProcessPoolExecutor patches runLog.LOG.logger.handle
        # Instead, we patch the lowest level thing that handles emitting the record to the stdout
        records: list[logging.LogRecord] = []
        with patch.object(runLog.LOG.logger.handlers[0], "emit", records.append):
            with LogAwareProcessPoolExecutor(max_workers=2) as pool:
                pending = [pool.submit(_workProxy) for _ in range(nTasks)]
                procs: set[int] = set()
                for completed in as_completed(pending):
                    currentProc = pool.unwrap(completed.result())
                    procs.add(currentProc)
            # Emit the final warning report so we can see the repeated common warning
            runLog.warningReport()

        previousProc: int | None = None
        commonWarningCount = 0
        uniqueProcRegex = re.compile(r"magic=(\d+)")
        lines = [record.getMessage() for record in records]

        # Make sure the logs are emitted to the end user in a sequential manner, grouped by process
        for line in lines:
            if (match := uniqueProcRegex.search(line)) is None:
                if "Common warning" in line:
                    # Are we in the initial emmittance of the warning, or the warning report at the very end?
                    if previousProc is not None:
                        commonWarningCount += 1
                    else:
                        # warning summary at the end. Should have a record of each process emitting the warning
                        # The first number in the warning report is the number of repetitions
                        parts = line.split()
                        duplicates = int(parts[0])
                        self.assertEqual(duplicates, nTasks, msg="Expected one warning for each process")
                continue
            (currentProc,) = map(int, match.groups())
            if line.endswith("START"):
                previousProc = currentProc
            else:
                self.assertIsNotNone(previousProc, f"Something matched that should not have: line={line}")
                self.assertEqual(
                    currentProc, previousProc, msg=f"Expected all process logs to be sequential: line={line}"
                )
            if line.endswith("END"):
                # We have reached the end of the logs for this process
                previousProc = None
        self.assertEqual(commonWarningCount, 1, msg="Warning duplication via single=True did not work")
