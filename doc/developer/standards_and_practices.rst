.. _armi-stds:

**********************************
Standards and Practices for Coding
**********************************

Subpart 2.7 402 of `NQA-1 <http://nqa-1.com/files/NQA-1%20Nuclear%20Quality%20Manual.pdf>`_ states, "Software design verification shall evaluate... the design approach and ensure internal completeness, consistency, clarity and correctness." The ARMI coding Standards and Practices below are our guidelines to meet goals of NQA-1.

Good Pull Requests
==================
.. important :: This section is written to the PR author, but serves as a checklist for the PR reviewer.

A good commit is like a sentence; it expresses one complete thought. In that context, a good Pull Request (PR) is like a paragraph; it contains a few sentences that contain one larger thought. A good PR is *not* a chapter or an entire book! It should not contain multiple independent ideas.

One Idea = One PR
-----------------
.. important :: If you *can* break a PR into smaller PRs, containing unrelated changes, please do.

It is a discourtesy to your reviewer to make them review a PR with multiple, unrelated changes. It forces them to look at every line of diff in the PR and figure out which change it belongs to. They are busy people, and it will save them time and effort if the PR only has one main idea. If your PR is smaller, the quality of the review will be higher.

Don't open until it is ready
----------------------------
.. important :: Wait until the PR is complete to open it.

Your PR isn't complete when the code works, it is complete when the code is polished and all the tests are written and working. The idea here is: as soon as you open a PR, people will start spending their time looking at it. And their time is valuable. Even though GitHub allows you to `open a Draft PR <https://github.blog/2019-02-14-introducing-draft-pull-requests/>`_, this is not the default option in ARMI. It should not be your workflow to open a Draft PR by default. We prefer to keep the PR list as short as possible. A good rule of thumb is: don't open a PR until you think it is ready for final review.

Test It
-------
.. important :: If a PR does not have any changes to testing, it probably is not complete.

Unless a PR is just documentation or linting, it almost certainly needs testing. For example:

* If a PR adds new code, that code **needs** new tests.
* If a PR changes existing code, there should be corresponding test changes.
* If a PR fixes a bug, there should be a test to prove the bug is fixed.

If the changes in the PR are worth the time to make, they are worth the time to test. Help your reviewer by proving your code works.

.. tip :: The ARMI maintainers will notice if your PR lowers the code coverage, and that could block your PR.

When writing tests, consider the following best practices:

* tests should be short and fast
* each function should have its own unit test
* tests should cover all the normal cases, but also the edge cases
* where possible, test scientific invariants: symmetry, positivity, conservation, etc
* prefer approximate equality (``self.assertAlmostEqual``) over exact equality
* ensure all tests are deterministic (random test values make debugging broken tests difficult)
* write regression tests for bugs

Document It
-----------
.. important :: If it isn't documented, it doesn't exist.

Here documentation takes two forms: in the code itself, and in the ``doc'` directory.

We auto-document the API, so always add or improve docstrings to match your work. Your docstring language should be clear and concise. Write for an audience who is busy working right now and wants to learn the important information at a glance. They need some nitty-gritty detail to fix a bug without you.

When it comes to formal documentation (in ``doc/``), write for an audience who is new to the code base and a few years in the future. Write as if the person cannot speak to you personally and will have to rely on the docs. They need to understand high-level concepts in the ARMI ecosystem, and they would love to see worked examples of exactly what they are doing now.

Always check if your current work is putting existing documentation out of date.

Watch for Requirements
----------------------
When you are touching code in ARMI, watch out for the docstrings in the methods, classes, or modules you are editing. These docstrings might have bread crumbs that link back to requirements. Such breadcrumbs will look like:

.. code-block::

    """
    .. impl: This is an requirement implementation breadcrumb.
        :id: I_ARMI_ABCDEFG3
        :implements: R_ARMI_ABCDEFG

        This will only exist in the code, not the docs or test files.

    .. test: This is a requirement test breadcrumb, in a test file.
        :id: T_ARMI_ABCDEFG2
        :implements: R_ARMI_ABCDEFG

        This will only exist in a test file, not the docs or the primary codebase.

    """

If you touch any code that has such a docstring, even at the top of the file, you are responsible for not breaking that requirement. And you will be required to explicitly call out that you touch such code in your PR.

Your PR reviewer will take an extra look at any PR that touches a requirement's test or implementation. And you will need to add a special note in your PR description, under a field called "One-line Impact on Requirements". This note can be as long as it needs to be, but can only be on one line.

Standards and Practices
-----------------------
The code in your Pull Request should follow agreed upon best practices. For a complete list of those, please see below.


Good Commit Messages
====================
Your feature branch may have many commits in it. Often the commit messages of those commits are not important. What is important is the final commit message that makes it into the ``main`` branch. The following rules apply to those, final, ``main`` branch commits.

The ARMI project follows a few basic rules for "good" commit messages:

* The purpose of the message is to explain to the changes you made to a stranger 5 years from now.
* Keep your writing short and to the point.
* The first line of each commit must be shorter than 50 characters.
* The message should end with ``(#1234)`` where the number is the number of your GitHub Pull Request.
* Commit messages should be active voice, present tense.
* Multi-line comments are allowed, but make sure the second line of the commit is blank:

.. code-block::

    Adding this commit for REASONS.

    Here is some super important extra info.
    Oh, there is so much extra info.
    This section
    * is
    * totally
    * optional.

Responsible use of Large Language Models (LLMs)
===============================================
ARMI is used by TerraPower, LLC and other organizations to perform nuclear reactor simulation and analyses. Because of this, ARMI maintains a strong quality program that requires a human to be held responsible for all changes to the codebase. Additionally, ARMI's Contributor License Agreement (CLA) requires that `work submitted is your own <https://github.com/terrapower/armi/blob/6b5208e8ef95620fb0ce993e000043f3147faabe/CONTRIBUTING.md?plain=1#L23>`_, and you `hold the copyright to any work submitted <https://github.com/terrapower/armi/blob/6b5208e8ef95620fb0ce993e000043f3147faabe/CONTRIBUTING.md?plain=1#L45>`_. Because an LLM cannot be held responsible or accountable for quality or saftey, cannot be considered original work, and cannot hold copyright, ARMI contributions must adhere to the following requirements:

1. All code, comments, and associated documentation generated by an LLM must be reviewed and edited for conciseness and correctness by a human before submitting a GitHub PR or Issue.
2. Tests for code generated by an LLM shall be written by a human.
3. Fully agentic PRs or Issues will not be accepted. (To that end, PR and Issue titles and descriptions shall be written by a human.)
4. Pull Request reviews must be performed by humans.

PRs and Issues that violate the above rules may be summarily closed.

Code formatting with ruff
=========================
ARMI uses the Python code formatter `ruff <https://docs.astral.sh/ruff/>`_. So while developing code
in ARMI it is important to remember to us the ``ruff`` formatter before pushing any code to the
repo. All changes pushed to ARMI on github.com will be automatically checked to see if they conform
to the ``ruff`` code formatter standards.

The ``ruff`` formatter provides 100% consistency in ARMI for: whitespace, line length, trailing
commas, and string formatting. And it is easy to run on the command line:

.. code-block:: bash

    ruff format .

Code linting with ruff
======================
ARMI also uses the amazing Python linter `ruff <https://docs.astral.sh/ruff/>`_. Again, any new code
you add must have zero ``ruff`` warnings or errors.

This is very easy to run on the command line:

.. code-block:: bash

    ruff check . --fix

Remove commented-out code
=========================
If you were testing code and you commented out a block, delete it before sending it in for code
review/production. If you want to see the old code later, it will still be in the Git history.

Avoid hard-coding run parameters
================================
Use the global settings object ``self.cs`` for most user-setable parameters that determine the run
environment, etc. This will help keep the amount of repeated code down.

Also, do not **ever** code the following things into the code: user names, passwords, or file paths
on your computer. Use environmental variables where possible and user-configurable settings
elsewhere. You can also use the ``armi.ROOT`` variable (for the active code directory) or
``armi.RES`` (for the "resources" directory), and some other useful root-level variables.

Avoid the global keyword
========================
At all costs, avoid use of the ``global`` keyword in your code. Using this keyword can, and usually does, create
extremely fragile code that is nigh-impossible to use a debugger on. Especially as part of object-oriented programming,
this is extremely lazy design. A careful reader might notice that there are several files in ARMI that are currently
using the ``global`` keyword. These are all schedule for a refactor to remove the use of ``global``. But, for now,
changing the code would cause more annoyance for the ARMI ecosystem userbase than fixing it would. Still, all of those
instance in ARMI will be fixed soon.

No new uses of ``global`` will make it through the ARMI pull request process.

Naming conventions
==================

.. note::
   There is a good argument to make that ARMI's use of ``camelCase`` makes the code less readable than if ARMI
   used ``snake_case``. Unfortunately, making the switch now would affect such a large percentage of the API that
   it would be more hassle for our user base than it is worth to change.

Use meaningful names
--------------------
Use descriptive names for variables, functions, methods, classes, and files. This might mean using a longer name like
``correlationMatrix`` instead of a shorter one like ``cm``.

General conventions
-------------------

Here are some general naming guidelines that are always applicable, but particularly applicable to public classes,
functions, and methods and their signatures (the signature includes the parameters):

* Variables that you designate as unused should be prefaced with an underscore (``_``).
* Do not use Python `reserved keywords <https://realpython.com/lessons/reserved-keywords/>`_ as variable names.
* Try to use names that are pronounceable. (Well-established variable names from equations are acceptable.)
* Keep names concise and expressive. (An exception is test method names, which may be longer and more
  descriptive.)
* Avoid abbreviations and acronyms, unless they are well understood by subject-matter experts (e.g. DB for database,
  XS for cross-sections, BU for burn up). When using acronyms or abbreviations with ``camelCase`` or ``PascalCase``:

  * Use the same case for two-letter acronyms/abbreviations (e.g. ``diskIO``, ``ioOperation``)
  * Use different case for acronyms/abbreviations with more than two characters (e.g. ``renderHtml()``, ``path``)

For consistency, use the following naming conventions:

package names
    Python packages, i.e. folders with an ``__init__.py``, **shall** use ``camelCase``.

module names
    Python modules, i.e. python files, **shall** use ``camelCase``.

    **Caveat:** Test modules are prefixed with ``test_``.

module constants
    Module-level "constants" **shall** be all capitals with an underscore separating words.

function names
    Functions **shall** use ``camelCase``. If the function is only intended to be used within that module, prefix
    it with a single leading underscore to indicate it is "module protected."

variable names
    Use ``camelCase``. In the odd scenario that the variable is not used (e.g. a method returns a
    tuple and you only want the first item), prefix it with a single leading underscore to indicate it is
    "module protected."

class names
    Classes **shall** use ``PascalCase``. If the class is only intended to be inherited by other classes within
    the module, prefix the class name with an underscore to indicate it is "module protected."

class attribute, instance attribute and method names
    Use ``camelCase``. If the method is only intended to be used within that module, prefix it with a single
    leading underscore to indicate it is "class protected."

test class and test function names
    See :ref:`unit-tests` for test function and class naming conventions.

Naming quick-reference
----------------------

.. list-table::
    :widths: 40 30 30
    :header-rows: 1

    * - Item to be named
      - Public
      - Private
    * - package

        (folder with an ``__init__.py``)
      - ``packageName``
      - N/A
    * - module

        (a ``.py`` file)
      - ``moduleName``
      - N/A
    * - module constant
      - ``SPEED_OF_LIGHT_IN_METERS_PER_SECOND``
      - ``_ONE_OVER_PI``
    * - method or function
      - ``doSomeAction()``
      - ``_doSomeAction()``
    * - class or instance attribute
      - ``assemblies``
      - ``_assemblies``
    * - variable names
      - ``linearHeatGenerationRate``
      - ``_unusedDescription``

        There are not "private" variables, use this for an unused variable.

Common naming conventions within ARMI
-------------------------------------
Single character variable names are not usually "clear" or "concise"; however, the following variables are a
well-established convention within ARMI and should be used by developers:

    * ``r`` when referring to a reactor, and
    * ``o`` when referring to a operator

Other names are also consistently used throughout ARMI for specific objects:

* ``cs`` when referring to a :py:class:``armi.settings.Settings`` class; this should not be confused with
  the ``.settings`` attribute of ``ArmiObject``.
* ``lib`` when referring to a cross section library (would have been better as ``xsLib``)


Prefer shorter methods
======================
A method should have one clear purpose. If you are writing a method that does one thing after the other,
break it up into multiple methods and have a primary method call them in order. If your method is longer
than 100 lines, see if you can't break it up. This does a few things:

1. It makes the code easier to read.
2. It makes the code chunks more reusable.
3. It makes the code easier to test.
4. It makes the code easier to profile, for performance.

Avoid repeating code
====================
In other words, don't repeat yourself. (`D. R. Y. <https://en.wikipedia.org/wiki/Don't_repeat_yourself>`_).
Repetitious code is harder to read, and harderd for others to update. If you ever find yourself copying and pasting
code, consider pulling the repeated code out into its own function, or using a loop.

Public methods should have docstrings
=====================================
Always create the `proper docstrings <https://numpydoc.readthedocs.io/en/latest/example.html>`_ for all public
functions and public classes.

.. _unit-tests:

Unit tests
==========
All ARMI developers are required to write unit tests.

.. important ::
    If you add a new function to the code base, you are required to add unit tests to cover that function.

ARMI uses the ``pytest`` library to drive tests, therefore tests need to be runnable from the commandline by
``python -m pytest armi``. Furthermore, for consistency:

* Each individual unit test should take under 10 seconds, on a modern laptop.
* All unit tests should be placed into a separate module from production code that is prefixed with ``test_``.
* All unit tests should be written in object-oriented fashion, inheriting from ``unittest.TestCase``.
* All test method names should start with ``test_``.
* All test clases should be of the form ``TestXYZ``.
* All test method names should be descriptive. If the test method is not descriptive enough, add a docstring.
* Unit tests should have at least one assertion.

Import statements
=================
Python allows many variations on the import statement, including relative imports, renaming and others. We prefer:

#. one import per line,
#. no relative imports
#. no periods
#. explicit module/namespace usage

Import ordering
---------------
For consistency, import packages in this order:

1. Python built-in packages
2. External third-party packages
3. ARMI modules

Place a single line between each of these groups, for example:

.. code-block:: python
    :linenos:

    import os
    import math

    import numpy as np
    from matplotlib import pyplot

    from armi import runLog

Don't create naked exceptions.
==============================
When creating ``try``/``except`` blocks, a naked exception is when the ``except`` command is not
followed by a specific exception type. Naked exceptions hide a lot of sins, particularly unexpected
bugs. `This article <http://www.wilfred.me.uk/blog/2013/11/03/no-naked-excepts/>`_ explains the concept well,
as well as a few exceptions to this general rule.

Examples:

Bad

::

    >>> try:
    >>>     stuff()
    >>> except:
    >>>     runLog.warning('Some error occurred in stuff().')

Good (for one exception type)

::

    >>> try:
    >>>     stuff()
    >>> except AttributeError:
    >>>     runLog.warning('Some error occurred in stuff().')

Good (for multiple exception types)

::

    >>> try:
    >>>     stuff()
    >>> except (ZeroDivisionError, FloatingPointError):
    >>>     runLog.warning('Some error occurred in stuff().')


Data model
==========
Any reactor state information that is created by an ``Interface`` should be stored in the ARMI data model. The goal
is that given minimal information (i.e. case settings and blueprints) ARMI should be able to load an entire reactor
simulation from a given database. If you add state data to your modeling that isn't stored in the reactor, or add
new input files, you will break this paradigm and make everyone's life just a little bit harder.

Input files
===========
ARMI developers **shall** use one of the following well-defined, Python-supported, input file formats.

.json
    JSON files are used for a variety of data-object representations. There are some limitations of
    JSON, in that it does not easily support comments. JSON is also very strict.

.yaml
    YAML files are like JSON files but can have comments in them.

General do's and don'ts
=======================

Do not use ``print``
    ARMI code should not use the ``print`` function; use one of the methods within ``armi.runLog``.

Do not add new ``TODO`` statements to the repo.
    If your new ``TODO`` statement is important, it should be a GitHub Issue. Similarly, never mark
    the code with ``FIXME`` or ``XXX```; open a ticket.

Do not link GitHub tickets or PRs in code.
    The idea in ARMI is that either something is worth documenting well in a docstring, or the docs,
    or it is not. And just linking a ticket or PR in a docstring is not helpful.
