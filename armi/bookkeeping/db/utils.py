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
"""Multiprocessing capabilities for processing database statepoints."""

import typing
from collections.abc import Callable
from concurrent.futures import as_completed
from pathlib import Path

from armi import runLog
from armi.bookkeeping.db import Database
from armi.reactor.reactors import Reactor
from armi.utils.logAwareProcessPool import LogAwareProcessPoolExecutor

# NOTE After we drop support for python < 3.12, we can use generics in the function def
#      like collectAcrossStates[T] but for now we need this TypeVar
T = typing.TypeVar("T")


def _workerMiddle(
    f: Callable[[Reactor], T], dbf: str | Path, statepoint: tuple[int, int] | tuple[int, int, str | None]
) -> T:
    """Function that loads the db and processing the user-requested state point."""
    statePointName = statepoint[2] if len(statepoint) == 3 else None
    with Database(dbf, "r") as db:
        # Use allowMissing=True to support opening databases created with different
        # applications than the one processing the state. See Database.loadReadOnly
        r = db.load(statepoint[0], statepoint[1], statePointName=statePointName, allowMissing=True)
    return f(r)


def collectAcrossStates(
    dbf: str | Path,
    f: Callable[[Reactor], T],
) -> dict[tuple, T]:
    """Apply a processing function to statepoints in a database in parallel.

    This is intended to be a post-processing utility. Given you have some database
    from a run, you want to collect data across each of the statepoints. You have some
    processing function ``f`` that takes a reactor, does some processing, and returns
    useful data from that reactor. This function will

    1. distribute the work across all the statepoints in the database,
    2. load a reactor at each statepoint,
    3. pass the reactor to the function ``f`` and collect output type ``T``
    4. return a dictionary with all the results, keyed by their cycle/node/name statepoints

    Parameters
    ----------
    dbf
        Path to the database you wish to process
    f
        Function to be applied to a reactor loaded at each statepoint

    Returns
    -------
    dict
        Keys signal statepoints. Values are the application of ``f(r)`` to the reactor
        loaded at that statepoint

    Notes
    -----
    It may appear that logs are hanging once the work starts. This is because logs are captured
    on each worker process and emitted only when the worker completes its task. This way, logs are
    emitted sequentially by worker and not interwoven with logs from other workers at different points
    in their execution.

    Examples
    --------
    Very simple, overly simple processing function. But you can write more complicated ones too!
    >>> def getKeff(r):
    ...     return r.core.p.keff

    >>> results = collectAcrossStates(myDB, getKeff)

    This would be similar to something like
    >>> results = {}
    >>> with Database(myDB) as db:
    ...     for state in db.genTimeSteps():
    ...         r = db.load(state[0], state[1])
    ...         thisResult = getKeff(r)
    ...         results[state] = thisResult
    """
    # Get the possible states to process
    with Database(dbf) as db:
        states = set(db.genTimeSteps())

    runLog.important(f"Processing {len(states)} states from {dbf}.")
    resultsByState: dict[tuple, T] = {}

    with LogAwareProcessPoolExecutor(max_workers=len(states)) as pool:
        pending = {pool.submit(_workerMiddle, f, dbf, sp): sp for sp in states}
        for future in as_completed(pending):
            state = pending[future]
            try:
                # result and logs
                bundle = future.result()
            except Exception as ee:
                raise RuntimeError(state) from ee
            # emit the logs
            result = pool.unwrap(bundle)
            resultsByState[state] = result
    runLog.extra(f"Done processing {dbf}")
    return resultsByState
