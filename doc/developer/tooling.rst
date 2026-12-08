.. _armi-tooling:

**************************
Tooling and Infrastructure
**************************

Packaging and Dependency Management
===================================
There are many ways to manage and package a Python project. We try to centralize as much of this as possible in a ``pyproject.toml``, following existing conventions. In particular, we follow `the official Python packaging guidance <https://packaging.python.org/en/latest/>`_.

pyproject.toml
--------------
As much as possible, the ARMI team will try to centralize our installation and build systems through
the top-level ``pyproject.toml`` file. The only exception will be our documentation, which has much
customization done through the Sphinx ``doc/conf.py`` file.

The packages listed in the ``dependencies`` argument to ``[project]`` are meant to express, as
abstractly as possible, the packages that need to be installed **somehow** for the package to work.
In addition, ``[project.optional-dependencies]`` are used to specify other packages that are not strictly required,
but if installed enable extra functionality, like unit testing or building documentation.

Third-Party Licensing
---------------------
Be careful when including any dependency in ARMI (say in the ``pyproject.toml`` file), do not include anything with a license that supersedes our Apache license. For instance, any third-party Python library included in ARMI with a GPL license will make the whole project fall under the GPL license. But a lot of potential users of ARMI will want to keep their work private, so we can not allow any GPL dependencies.

For that reason, it is generally considered best-practice in the ARMI ecosystem to only use third-party Python libraries that have MIT or BSD licenses.

Versions of Python Supported
----------------------------
ARMI will try to support the same versions of Python that the Python org itself supports. For a current listing, see
their `versions page <https://devguide.python.org/versions/>`_. We feel that in the nuclear space, security updates are
important. However, the exact versions of Python ARMI supports at any one moment will depend on where we are in a
release cycle. And we reserve the right to drop support for any version of Python if we have a special dependency-
specific security concern.


Releasing a New Version of ARMI
===============================
We use the common ``major.minor.bump`` version scheme where a version string might look like ``0.1.7``, ``1.0.0``, or
``12.3.123``. Each number has a specific meaning:

* ``major`` - Revved for major milestones of the ARMI project.
* ``minor`` - Revved for the usual release, real feature work completed.
* ``bump`` - Revved for very small releases, but still well-tested with a stable API.

**NOTE**: Changes to documentation or testing probably do not deserve a version bump.

**Any change to a major or minor version is considered a release.**

Only a core member of the ARMI team may release a new version, or add a tag of any kind to the repository. The rule is
*the only tags in the ARMI repo are for official versions*. If you want to release a version of ARMI, you will need
admin privileges to multiple TerraPower repos on GitHub.

Every release should follow this process:

1. Ensure all unit tests pass and the documentation is building correctly.
2. Create a release PR:

    - Bump the ``version`` string in ``pyproject.toml``.
    - Now that the release is done, hard-copy the SCR information into the last release's RST file, so we don't keep regenerating it: ``doc/release/x.y.rst``.
    - Update the commit in ``doc/qa_docs/scr.rst`` to the release commit.

3. Tag the commit after it goes into the repo:

    - From this commit: ``git tag -a 1.0.0 -m "Release v1.0.0"``
    - Or from another commit: ``git tag -a 1.0.0 <commit-hash> -m "Release v1.0.0"``
    - Pushing to the repo: ``git push origin 1.0.0``
    - **NOTE** - The ONLY tags in the ARMI repo are for official version releases.

4. Also add the release notes on `the GitHub UI <https://github.com/terrapower/armi/releases>`__.
5. Follow the instructions `here <https://github.com/terrapower/terrapower.github.io>`_ to archive the new documentation.
6. Tell everyone!

Logging with runLog
===================
ARMI provides a logging tool, ``runLog``, to be used in place of ``print`` for all logging during a simulation. It is
very easy to use:

.. code-block:: python

    from armi import runLog

    runLog.debug("This will only be seen if you run in debug mode.")
    runLog.info("Default log level.")
    runLog.error("The run will die or the results are invalid. Raises RuntimeError by default.")
    runLog.error("The run will die, by raising FileNotFoundError.", errType=FileNotFoundError)

.. note::
    Calling ``runLog.error(msg)`` will log the ``msg`` in question and then raise Python's ``RuntimeError`` by default;
    which will kill the run unless the ``Error`` is caught and handled. You can also pass in an optional ``errType``
    parameter and pass in the ``Exception`` subclass to be raised.

When an ARMI simulation is run, it will be run at a particular log level. All log messages that are
at or above that log level will be seen during the simulation and in the final log files. To control
the log level of an ARMI run, you use the setting ``verbosity`` in your settings file. You will
probably be running ARMI in a parallel mode, and if you want the child processes to have a different
log level than the main process, you can set ``branchVerbosity`` to the desired verbosity of all the
child processes.

For reference, here are the log levels that ARMI supports:

.. list-table::
    :widths: 20 20 60
    :header-rows: 1

    * - Level
      - Value
      - When to Use
    * - debug
      - 10
      - This will only be seen if the simulation is run in debug mode.
    * - extra
      - 15
      - More detailed than will normally be seen in a usual simulation.
    * - info
      - 20
      - Use only for things that important enough to be visible during every normal simulation.
    * - important
      - 25
      - More important than the default log level, but not a problem or issue.
    * - prompt
      - 27
      - RESERVED for the ARMI CLI.
    * - warning
      - 30
      - Use ONLY for issues that may invalidate the simulation results.
    * - error
      - 40
      - Use ONLY for problems that halt the program or invalidate the simulation results.
    * - header
      - 100
      - Use ONLY to define major sections in the log files.


Blocking Duplicate Logs
-----------------------
Sometimes you want to add a log message, but based on program logic it might pop up in the final log
file multiple times, even thousands of times. And probably you do not want that. Happily, the
``runLog`` tool provides a simple argument that will stop a single log line from being logged more
than once.

Here is a (silly) example of a heavily duplicate log message:

.. code-block:: python

    for _i in range(1000):
        runLog.warning("Something wicked this way comes.")

That log message gets printed 1,000 times, but we can ensure it is only printed once:

.. code-block:: python

    for _i in range(1000):
        runLog.warning("Something wicked this way comes.", single=True)

Obviously, this will not be useful in every scenario. But it is a handy tool to clean up your log files.


Module-Level Logging
--------------------
The ``runLog`` tool also allows for you to log one module differently from the rest of the code
base. For instance, you could set the log level to "debug" in just one Python file, to help testing
during development.

That functionality is provided by what might look like a bare Python logging import, but is actually
calling the same underlying ``armi`` logging tooling:

.. code-block:: python

    import logging
    runLog = logging.getLogger(__name__)

In either case, you can then log using the same, easy interface:

.. code-block:: python

    runLog.info('Normal stuff.')
    runLog.error('Oh no!')

Finally, you can change the logging level in the above scenario by doing:

.. code-block:: python

    runLog.setVerbosity(logging.DEBUG)
    # or
    runLog.setVerbosity('debug')
