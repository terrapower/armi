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

"""
The generic Block base class. This is meant to be the basis of all Blocks you use in your modeling. ARMI encourages you
to build your own subclass of an ARMI Block type, to simplify your reactor blueprints.

Blocks are axial chunks of assemblies. They contain most of the state variables, including power, flux, and homogenized
number densities. Blocks are further divided into components.
"""
from armi.reactor.components import Component
from armi.reactor.composites import Composite

class ComponentGroup(Composite):
    """
    A container of Component objects that can be placed in blocks alongside individual Components.

    This is a simple wrapper around the `Composite` class with a modified `_childTypes` attribute.
    """

    def __init__(self, name: str):
        """
        Create a ComponentGroup

        Parameters
        ----------
        name : str
            The name of this ComponentGroup
        """
        Composite.__init__(self, name)
        self._childTypes = [Component]
