# Copyright 2019 TerraPower, LLC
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
"""Test of CCCC readers and writers."""

import io
import unittest
from copy import deepcopy

from armi.nuclearDataIO import cccc
from armi.utils.directoryChangers import TemporaryDirectoryChanger


class MockBinaryRecordReader(cccc.BinaryRecordReader):
    """For testing purposes only; this class reverses an optimization in BinaryRecordReader by removing _readMatrix."""

    def rwMatrix(self, contents, *shape):
        return cccc.BinaryRecordReader.readMatrix(self, contents, *shape)

    def rwDoubleMatrix(self, contents, *shape):
        return cccc.BinaryRecordReader.rwDoubleMatrix(self, contents, *shape)

    def rwIntMatrix(self, contents, *shape):
        return cccc.BinaryRecordReader.rwIntMatrix(self, contents, *shape)


class TestCcccIOStream(unittest.TestCase):
    def setUp(self):
        self.td = TemporaryDirectoryChanger()
        self.td.__enter__()

    def tearDown(self):
        self.td.__exit__(None, None, None)

    def test_initWithFileMode(self):
        self.assertIsInstance(cccc.Stream("some-file", "rb"), cccc.Stream)
        self.assertIsInstance(cccc.Stream("some-file", "wb"), cccc.Stream)
        self.assertIsInstance(cccc.Stream("some-file", "r"), cccc.Stream)
        self.assertIsInstance(cccc.Stream("some-file", "w"), cccc.Stream)
        with self.assertRaises(KeyError):
            cccc.Stream("some-file", "bacon")

    def test_deepcopy(self):
        dc = cccc.DataContainer()
        stream = cccc.StreamWithDataContainer(dc, "some-file", "w")
        dc.val = "hi"

        stream2 = deepcopy(stream)
        self.assertEqual(stream2._data.val, "hi")


class TestCcccBinaryRecord(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.writerClass = cccc.BinaryRecordWriter
        cls.readerClass = cccc.BinaryRecordReader

    def setUp(self):
        self.streamCls = io.BytesIO

    def test_writeAndReadSimpleIntegerRecord(self):
        value = 42
        stream = self.streamCls()
        with self.writerClass(stream) as writer:
            writer.rwInt(value)
        with self.readerClass(self.streamCls(stream.getvalue())) as reader:
            self.assertEqual(writer.numBytes, reader.numBytes)
            self.assertEqual(value, reader.rwInt(None))
        self.assertEqual(4, writer.numBytes)

    def test_writeAndReadSimpleFloatRecord(self):
        stream = self.streamCls()
        value = -33.322222
        with self.writerClass(stream) as writer:
            writer.rwFloat(value)
        with self.readerClass(self.streamCls(stream.getvalue())) as reader:
            self.assertEqual(writer.numBytes, reader.numBytes)
            self.assertAlmostEqual(value, reader.rwFloat(None), 5)
        self.assertEqual(4, writer.numBytes)

    def test_writeAndReadSimpleStringRecord(self):
        stream = self.streamCls()
        value = "Howdy, partner!"
        size = 8 * 8
        with self.writerClass(stream) as writer:
            writer.rwString(value, size)
        with self.readerClass(self.streamCls(stream.getvalue())) as reader:
            self.assertEqual(writer.numBytes, reader.numBytes)
            self.assertEqual(value, reader.rwString(None, size))
        self.assertEqual(size, writer.numBytes)

    def test_readPartialRecord(self):
        """Not reading an entire record raises an exception."""
        # Create a record with two pieces of data, and only read one
        stream = self.streamCls()
        value = 99
        with self.writerClass(stream) as writer:
            writer.rwInt(value)
            writer.rwInt(value)

        self.assertEqual(8, writer.numBytes)
        with self.assertRaises(BufferError):
            with self.readerClass(self.streamCls(stream.getvalue())) as reader:
                self.assertEqual(value, reader.rwInt(None))

    def test_readingBeyondRecordRaisesException(self):
        # Create a record with two pieces of data, and only read one
        stream = self.streamCls()
        value = 77
        with self.writerClass(stream) as writer:
            writer.rwInt(value)

        self.assertEqual(4, writer.numBytes)
        with self.assertRaises(BufferError):
            with self.readerClass(self.streamCls(stream.getvalue())) as reader:
                self.assertEqual(value, reader.rwInt(None))
                self.assertEqual(4, reader.rwInt(None))


class TestOptimizedBinaryRecord(TestCcccBinaryRecord):
    """Testing that the optimized BinaryRecordReader matches the older, unoptimized version."""

    def test_optimizedReaderMatchesSimple(self):
        """Ensure the optimized BinaryRecordReader._readMatrix does not affect the output."""
        value = "Howdy, partner!"
        size = 8 * 8
        for readerClass in [self.readerClass, MockBinaryRecordReader]:
            stream = self.streamCls()
            with self.writerClass(stream) as writer:
                writer.rwString(value, size)

            with readerClass(self.streamCls(stream.getvalue())) as reader:
                self.assertEqual(writer.numBytes, reader.numBytes)
                self.assertEqual(value, reader.rwString(None, size))
            self.assertEqual(size, writer.numBytes)


class TestCcccAsciiRecord(TestCcccBinaryRecord):
    """Runs the same tests as TestCcccBinaryRecord, but using ASCII readers and writers."""

    @classmethod
    def setUpClass(cls):
        cls.writerClass = cccc.AsciiRecordWriter
        cls.readerClass = cccc.AsciiRecordReader

    def setUp(self):
        self.streamCls = io.StringIO

    def test_write_buffer_to_stream(self):
        reader = self.readerClass(self.streamCls())
        reader.data = [str(i) for i in range(io.DEFAULT_BUFFER_SIZE + 12)]
        reader._write_buffer_to_stream(10)
        # numBytes is only updated in various workflows
        self.assertEqual(reader._getPackedNumBytes(), 0)

        # but the method _getPackedNumBytes should still work
        nBytes = 123
        reader.numBytes = nBytes
        self.assertEqual(reader._getPackedNumBytes(), nBytes)

    def test_writeAndReadSimpleFloatRecord(self):
        stream = self.streamCls()
        value = -33.322222
        with self.writerClass(stream) as writer:
            writer.rwFloat(value)
        with self.readerClass(self.streamCls(stream.getvalue())) as reader:
            self.assertEqual(writer.numBytes, reader._getPackedNumBytes())
            self.assertAlmostEqual(value, reader.rwFloat(None), 5)
        self.assertEqual(4, writer.numBytes)
