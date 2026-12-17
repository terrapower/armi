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
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_start_method
from pathlib import Path

from armi import apps, getApp, mpiActions, runLog
from armi.bookkeeping.db import Database
from armi.reactor.reactors import Reactor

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


def _workerInit(app: apps.App, /):
    """Initialize a worker process.

    Arguments passed here are pickled from the main worker, sent to the child process, and
    then unpickled.

    Parameters
    ----------
    app
        Current global ARMI application from the main process.

    Notes
    -----
    We cannot call ``armi.configure(app, permissive=True)`` because the child process does not
    have the app, so it will still try to configure all the plugins and this has caused problems.
    Instead, we send the pickled app directly to the global on the child process.

    We need to initialize some parameters similar to what :func:`armi.configure` performs,
    but we cannot call :meth:`armi.apps.App.registerPluginFlags` because the pickled ``app``
    that we have already contains the attributes set in the flag registration.
    """
    import armi

    armi._app = app

    if get_start_method() != "fork":
        # fresh python interpreter => apply some globals from the app's plugin manager
        from armi import parameters

        parameters.collectPluginParameters(app.pluginManager)
        parameters.applyAllParameters()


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
    Because ``f`` is pickled and sent to the worker processes, it cannot be a lambda nor
    a local function (e.g., function defined inside another function). There will be errors.
    The return type ``T`` must be similarly pickle-able and discoverable.

    When running under MPI, no broadcasting nor collection across workers is performed. You
    may want the main worker to have all the data. If so, consider calling ``context.MPI_COMM.Bcast`` after
    this function exits.

    You may want to perform further analysis and having each worker handle a subset of all states is preferred.
    Then you won't need to take any further actions, because each worker will have a unique subset of the data.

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
        allStates = tuple(db.genTimeSteps())

    # Split up the states specific to this MPI worker
    localStates = tuple(mpiActions.MpiAction.mpiIter(allStates))

    resultsByState: dict[tuple, T] = {}

    if (app := getApp()) is None:
        raise RuntimeError("Need the ARMI application configured")

    nLocalStates = len(localStates)
    if nLocalStates == 0:
        # Nothing to be done
        return resultsByState

    runLog.important(f"Processing {nLocalStates} states of {len(allStates)} from {dbf}.")

    with ProcessPoolExecutor(max_workers=nLocalStates, initializer=_workerInit, initargs=(app,)) as pool:
        pending = {pool.submit(_workerMiddle, f, dbf, sp): sp for sp in localStates}
        for future in as_completed(pending):
            state = pending[future]
            try:
                result = future.result()
            except Exception as ee:
                raise RuntimeError(state) from ee
            resultsByState[state] = result
    runLog.extra(f"Done processing {dbf}")
    return resultsByState
