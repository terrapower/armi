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
"""Tests for the Statepoint object."""

import random
import string
from unittest import TestCase

from armi.bookkeeping.db.database import Statepoint

ASCII_CHARS_FOR_STATE = string.ascii_letters + string.digits + string.punctuation


class TestStatepoint(TestCase):
    @staticmethod
    def drawRandomNonNegativeInt():
        """A random integer greater than or equal to zero."""
        return random.randint(0, 100)

    @staticmethod
    def drawRandomStateName():
        """Random string of ASCII characters."""
        return "".join(random.sample(ASCII_CHARS_FOR_STATE, k=10))

    def test_unnamed(self):
        """Test simple attributes if no name is given."""
        c = self.drawRandomNonNegativeInt()
        n = self.drawRandomNonNegativeInt()
        sp = Statepoint.fromDatabaseTuple((c, n))
        self.assertEqual(sp.cycle, c)
        self.assertEqual(sp.node, n)
        self.assertIsNone(sp.name)

        self.assertEqual(len(sp), 2)

    def test_emptyName(self):
        """Ensure name is none if empty string given in tuple constructor."""
        c = self.drawRandomNonNegativeInt()
        n = self.drawRandomNonNegativeInt()
        sp = Statepoint.fromDatabaseTuple((c, n, ""))
        self.assertIsNone(sp.name)
        self.assertEqual(len(sp), 2)

    def test_named(self):
        """Test simple attributes if a name is given."""
        c = self.drawRandomNonNegativeInt()
        n = self.drawRandomNonNegativeInt()
        name = self.drawRandomStateName()
        sp = Statepoint.fromDatabaseTuple((c, n, name))
        self.assertEqual(sp.cycle, c)
        self.assertEqual(sp.node, n)
        self.assertEqual(sp.name, name)

        self.assertEqual(len(sp), 3)

    def test_namedUnpack(self):
        """Test item access with getitem.

        Exists to show support for users treating this like a tuple.
        """
        sp = Statepoint(
            self.drawRandomNonNegativeInt(), self.drawRandomNonNegativeInt(), name=self.drawRandomStateName()
        )
        self.assertEqual(sp[0], sp.cycle)
        self.assertEqual(sp[1], sp.node)
        self.assertEqual(sp[2], sp.name)

    def test_unnamedUnpack(self):
        """Test item access with getitem specifically if there is no name.

        Exists to show support for users treating this like a tuple.
        """
        sp = Statepoint(self.drawRandomNonNegativeInt(), self.drawRandomNonNegativeInt())
        self.assertEqual(sp[0], sp.cycle)
        self.assertEqual(sp[1], sp.node)
        with self.assertRaises(IndexError):
            sp[2]

    def test_unnamedIter(self):
        """Ensure we can iterate over entries by making a tuple."""
        c = self.drawRandomNonNegativeInt()
        n = self.drawRandomNonNegativeInt()
        sp = Statepoint(c, n)
        self.assertTupleEqual(tuple(sp), (sp.cycle, sp.node))

    def test_namedIter(self):
        """Ensure iteration also includes a name if given."""
        c = self.drawRandomNonNegativeInt()
        n = self.drawRandomNonNegativeInt()
        name = self.drawRandomStateName()
        sp = Statepoint(c, n, name=name)
        self.assertTupleEqual(tuple(sp), (sp.cycle, sp.node, sp.name))
