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

from typing import Any, Dict, Tuple

from armi.reactor.armiObject import ArmiObject
from armi.reactor.grids import IndexLocation

# Return type for the getHistories() method
#              param       time node      value
History = Dict[str, Dict[Tuple[int, int], Any]]
Histories = Dict[ArmiObject, History]
LocationHistories = Dict[IndexLocation, History]
