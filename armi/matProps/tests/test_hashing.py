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

"""Program that runs tests for the TestHashValues class."""

import os
import unittest

import armi.matProps


class TestHashValues(unittest.TestCase):
    """Testing the material hashing logic."""

    @classmethod
    def setUpClass(cls):
        cls.testDir = os.path.dirname(__file__)

    def test_hash(self):
        """Most basic test of the hash system."""
        testFileA = os.path.join(self.testDir, "testDir1", "a.yaml")
        testFileB = os.path.join(self.testDir, "testMaterialsData", "materialB.yaml")

        matA = armi.matProps.loadMaterial(testFileA, False)
        matB = armi.matProps.loadMaterial(testFileB, False)

        hA = matA.hash()
        hB = matB.hash()

        # NOTE: We cannot check exact hashes, because of OS differences
        self.assertEqual(len(hA), 40)
        self.assertEqual(len(hB), 40)
        self.assertNotEqual(hA, hB)

    def test_consistentHashing(self):
        """Ensure that the hashes of the same file do not change when reloaded."""
        testFile = os.path.join(self.testDir, "testDir1", "a.yaml")

        mat1 = armi.matProps.loadMaterial(testFile, False)
        mat2 = armi.matProps.loadMaterial(testFile, False)
        mat3 = armi.matProps.loadMaterial(testFile, False)

        hash1 = mat1.hash()
        hash2 = mat2.hash()
        hash3 = mat3.hash()

        self.assertEqual(hash1, hash2)
        self.assertEqual(hash2, hash3)
        self.assertEqual(hash3, hash1)
