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
"""A class to disentangle run logs when running across multiple processes."""

import logging
import typing
from collections.abc import Callable
from concurrent import futures
from multiprocessing import get_start_method
from unittest.mock import patch

import armi

T = typing.TypeVar("T")
P = typing.ParamSpec("P")


def _interceptLogs(f: Callable[P, T], *args: P.args, **kwargs: P.kwargs) -> tuple[T, logging.LogRecord]:
    """Capture any logs produced by the function.

    Parameters
    ----------
    f
        Function to be called
    args
        Any arguments to said function

    Returns
    -------
    payload : T
        Result of calling ``f(*args, **kwargs)``
    list[logging.LogRecord]
        Any log messages that were produced on the child process
    """
    logs: list[logging.LogRecord] = []
    with patch.object(armi.runLog.LOG.logger, "handle", logs.append):
        payload = f(*args, **kwargs)
    return payload, logs


def _workerInit(app: armi.apps.App, /):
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


class LogAwareProcessPoolExecutor:
    """Process pool executor - like object for managing :mod:`armi.runLog`.

    Notes
    -----
    This makes no effort to emit the logs in the same order as each call to :meth:`submit`.
    The promise is only that logs for each call to ``submit`` are sequential and not interspersed
    with logs from another call to :meth:`submit`.

    Examples
    --------
    >>> import os
    >>> from concurrent import futures

    >>> def fakeWork(work_counter: int, /):
    ...     my_process = os.getpid()
    ...     runLog.info(f"Info from {my_process} - {work_counter}")
    ...     time.sleep(random.random())
    ...     runLog.warning(f"Warning from {my_process} - {work_counter}")
    ...     runLog.warning("Common warning", single=True)
    ...     return my_process

    >>> with LogAwareProcessPoolExecutor() as pool:
    ...     pending = [pool.submit(fakeWork, w) for w in range(4)]
    ...     procs = set()
    ...     for completed in futures.as_completed(pending):
    ...         result = pool.unwrap(completed.result())
    ...         procs.add(result)

    This encapsulates some key behaviors:

    It acts mostly like a :class:`~concurrent.futures.ProcessPoolExecutor` with a ``submit`` method. The returned
    :class:`concurrent.futures.Future`` object contains the result of our ``fakeWork`` function and all the logs that
    were created during the invocation of ``fakeWork``.

    The :func:`concurrent.futures.as_completed` produces the results of these completed processes, which includes
    the "captured" logs. We pass the output of ``completed.result()`` to :meth:`unwrap` to emit the log records
    and strip out the "real" results generated from our process.

    What we are left with, in this example, is a set of all the process IDs. And, the logs emitted are grouped
    by process, so information from each child process is not interwoven through another process.

    See Also
    --------
    :meth:`submit` for information about submitting and what is returned

    :meth:`unwrap` for information about how to disentangle the bundle produced in :meth:`submit`
    """

    def __init__(
        self,
        /,
        *,
        max_workers: int | None = None,
    ):
        self.max_workers = max_workers
        self.__pool: None | futures.ProcessPoolExecutor = None

    def _init_pool(self, /):
        app = armi.getApp()
        if app is None:
            raise RuntimeError("ARMI application not configured!")
        return futures.ProcessPoolExecutor(max_workers=self.max_workers, initializer=_workerInit, initargs=(app,))

    def __enter__(self, /):
        """Initialize the process pool and prepare to do work."""
        self.__pool = self._init_pool()
        self.__pool.__enter__()
        return self

    def __exit__(self, /, *args):
        """Tear down the process pool."""
        if self.__pool is not None:
            self.__pool.__exit__(*args)
            self.__pool = None

    def submit(self, f: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs):
        """Submit the callable ``f(*args, **kwargs)`` to be invoked on a child process.

        Returns
        -------
        concurrent.futures.Future
            Object containing the output of ``f(*args, **kwargs)`` and the
            logs produced during that call on the child process. Calling
            :meth:`~concurrent.futures.Future.result` on this method will produce a tuple containing

                1. the result of calling ``f(*args, **kwargs)``, and
                2. all the logs generated in the worker process.

            :meth:`unwrap` will handle the emitting of these logs and return _just_ the object
        """
        if self.__pool is not None:
            return self.__pool.submit(_interceptLogs, f, *args, **kwargs)
        raise RuntimeError("Not expected to run outside of a context manager.")

    @staticmethod
    def map(*args, **kwargs) -> typing.NoReturn:
        raise NotImplementedError("Not a real pool. map is not implemented")

    @staticmethod
    def unwrap(bundle: tuple[T, list[logging.LogRecord]], /) -> T:
        """Separate and record the log messages and return just the object produced on the child process.

        Parameters
        ----------
        bundle
            The result of calling :meth:`submit` and getting a bundle containing

                1. the result of the wrapped function in :meth:`submit`, and
                2. the logs created in the worker process

        Returns
        -------
        T
            The first object in the bundle. The logs will be emitted in the order they were generated in the
            worker process prior to returning this object back to you.
        """
        outbound, records = bundle
        if (logger := armi.runLog.LOG.logger) is not None:
            for record in records:
                logger.handle(record)
        return outbound
