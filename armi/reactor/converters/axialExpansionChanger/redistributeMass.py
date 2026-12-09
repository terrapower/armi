# Copyright 2025 TerraPower, LLC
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

import re
import typing
from math import isclose
from textwrap import dedent

import numpy as np
from scipy.optimize import brentq

from armi import runLog
from armi.reactor.flags import Flags
from armi.utils import densityTools

if typing.TYPE_CHECKING:
    from armi.reactor.components.component import Component


class RedistributeMass:
    """Given ``deltaZTop``, add mass from ``fromComp`` and give it to ``toComp``.

    Parameters
    ----------
    fromComp
        Component which is going to give mass to toComp
    toComp
        Component that is recieving mass from fromComp
    deltaZTop
        The length, in cm, of fromComp being given to toComp
    initOnly
        Optional parameter to only initialize the class and not perform the redistribution. If True, the redistribution
        can be executed by calling :py:meth:`performRedistribution`.
    """

    def __init__(
        self, fromComp: "Component", toComp: "Component", deltaZTop: float, assemName: str, initOnly: bool = False
    ):
        self.fromComp = fromComp
        self.toComp = toComp
        self.assemblyName: str = assemName
        self.deltaZTop = deltaZTop
        self.massFrom: float = 0.0
        self.massTo: float = 0.0
        if not initOnly:
            self.performRedistribution()

    def performRedistribution(self):
        """Perform the mass redistribution after checking compatibility.

        This is the primary method expected to be invoked by callers. Other private
        methods can be overridden and extended by subclasses.
        """
        if self.compatabilityCheck():
            self._performRedistribution()

    def _performRedistribution(self):
        """Perform the mass redistribution between compatible components."""
        self.setNewToCompNDens()
        if self.fromComp.p.molesHmBOL is not None and self.toComp.p.molesHmBOL is not None:
            self._adjustMassParams()
        if self.fromComp.p.nHMAtBOL is not None and self.toComp.p.nHMAtBOL is not None:
            self._adjustNdensParams()
        self._adjustPinNDens()
        self._adjustDetailedNDens()
        # Temperature change MUST go last because it can change the volume of the components
        # and the pre-expansion / pre-distribution volumes control how much of what is moved
        self.setNewToCompTemperature()

    @property
    def fromCompVolume(self):
        return self.fromComp.getArea() * abs(self.deltaZTop)

    @property
    def toCompVolume(self):
        return self.toComp.getArea() * self.toComp.height

    @property
    def newVolume(self):
        """Compute and return the new post-redistribution volume of toComp."""
        return self.toCompVolume + self.fromCompVolume

    def compatabilityCheck(self) -> bool:
        """Ensure fromComp and toComp are the same material.

        Notes
        -----
        If the linked components are not the same material, we cannot transfer mass between materials because then the
        resulting material has unknown properties.

        Returns
        -------
        False if incompatible; true otherwise.
        """
        if self.fromComp.material.name != self.toComp.material.name:
            msg = f"""
            Cannot redistribute mass between components that are different materials!
                Trying to redistribute mass between the following components in {self.assemblyName}:
                    from --> {self.fromComp.parent} : {self.fromComp} : {self.fromComp.material.name}
                      to --> {self.toComp.parent} : {self.toComp} : {self.toComp.material.name}

                Instead, mass will be removed from ({self.fromComp} | {self.fromComp.material.name}) and
                ({self.toComp} | {self.toComp.material.name} will be artificially expanded. The consequence is that
                mass conservation is no longer guaranteed for the {self.toComp.getType()} component type on this
                assembly!
            """
            runLog.warning(dedent(msg), label="Cannot redistribute mass between different materials.", single=True)
            return False
        return True

    def setNewToCompNDens(self):
        """Calculate the post-redistribution number densities for toComp and determine how much mass is in play for
        fromComp and toComp.

        Notes
        -----
        Only the mass of ``toComp`` is changed in this method. The mass of ``fromComp`` is changed separately by
        changing the height of ``fromComp`` -- the number densities of ``fromComp`` are not modified. When
        redistributing mass, if ``fromComp`` and ``toComp`` are different temperatures, the temperature of
        ``toComp`` will change. See :py:meth:`setNewToCompTemperature`.
        """
        # calculate the mass of each nuclide and then the ndens for the new mass
        newNDens: dict[str, float] = {}
        nucs = self._getAllNucs(self.toComp.getNuclides(), self.fromComp.getNuclides())
        toVolume = self.toCompVolume
        fromVolume = self.fromCompVolume
        newVolume = toVolume + fromVolume
        for nuc in nucs:
            massByNucFrom = densityTools.getMassInGrams(nuc, fromVolume, self.fromComp.getNumberDensity(nuc))
            massByNucTo = densityTools.getMassInGrams(nuc, toVolume, self.toComp.getNumberDensity(nuc))
            newNDens[nuc] = densityTools.calculateNumberDensity(nuc, massByNucFrom + massByNucTo, newVolume)
            self.massFrom += massByNucFrom
            self.massTo += massByNucTo

        # Set newNDens on toComp
        self.toComp.setNumberDensities(newNDens)

    def setNewToCompTemperature(self):
        r"""Calculate and set the post-redistribution temperature of toComp.

        Notes
        -----
        Calculating this new temperature is non trivial due to thermal expansion. The following defines what the area
        of ``toComp`` is post-redistribution,

        .. math::

            A_1(\hat{T}) \left( H_1 + \delta \right) &= A_1(T_1) H_1 + A_2(T_2)\delta,\\
            A_1(\hat{T}) &= \frac{A_1(T_1) H_1 + A_2(T_2)\delta}{H_1 + \delta}.

        Where, :math:`A_1, T_1, H_1`, are the area, temperature, and height of ``toComp``, :math:`A_2, T_2`, are the
        area and temparature of ``fromComp``, :math:`\delta` is the parameter ``deltaZTop``, and :math:`\hat{T}` is
        the new temperature of ``toComp`` post-redistribution. ``scipy.optimize.brentq`` is used to
        find the root of the above equation, indicating the value for :math:`\hat{T}`
        that finds the desired area, post-redistribution of mass.
        """
        if isclose(self.fromComp.temperatureInC, self.toComp.temperatureInC, rel_tol=1e-09):
            # per isclose documentation, rel_tol of 1e-09 is roughly equivaluent to ensuring the temps are
            # the same to roughly 9 digits.
            newToCompTemp = self.toComp.temperatureInC
        else:
            targetArea = self.newVolume / (self.toComp.height + abs(self.deltaZTop))
            try:
                newToCompTemp = brentq(
                    f=lambda T: self.toComp.getArea(Tc=T) - targetArea,
                    a=self.fromComp.temperatureInC,
                    b=self.toComp.temperatureInC,
                )
            except ValueError:
                totalMass = self.massFrom + self.massTo
                newToCompTemp = (
                    self.massFrom / totalMass * self.fromComp.temperatureInC
                    + self.massTo / totalMass * self.toComp.temperatureInC
                )
                if (self.toComp.hasFlags(Flags.FUEL) or self.toComp.hasFlags(Flags.CONTROL)) or (
                    self.fromComp.hasFlags(Flags.FUEL) or self.fromComp.hasFlags(Flags.CONTROL)
                ):
                    msg = f"""
                    Temperature search algorithm in axial expansion has failed in {self.assemblyName}
                    Trying to search for new temp between
                        from --> {self.fromComp.parent} : {self.fromComp} : {self.fromComp.material.name} at {self.fromComp.temperatureInC} C
                        to --> {self.toComp.parent} : {self.toComp} : {self.toComp.material.name} at {self.toComp.temperatureInC} C

                    f({self.fromComp.temperatureInC}) = {self.toComp.getArea(Tc=self.fromComp.temperatureInC) - targetArea}
                    f({self.toComp.temperatureInC}) = {self.toComp.getArea(Tc=self.toComp.temperatureInC) - targetArea}

                    Instead, a mass weighted average temperature of {newToCompTemp} will be used. The consequence is that
                    mass conservation is no longer guaranteed for this component type on this assembly!
                    """  # noqa: E501
                    runLog.warning(dedent(msg), label="Temp Search Failure")
            except Exception as ee:
                raise ee

        # Do not use component.setTemperature as this mucks with the number densities we just calculated.
        self.toComp.temperatureInC = newToCompTemp
        self.toComp.clearCache()

    @staticmethod
    def _sortKey(item):
        """Break isotope string down by atomic weight, element, and metastable state for sorting.

        Raises
        ------
        RuntimeError
            If the string does not match the expected pattern.
        """
        pattern = re.compile(
            r"""
            ([a-zA-Z]{1,2}) # Element
            (\d{1,3})?      # atomic weight (optional, e.g., "C")
            ([a-zA-Z])?     # metastable state (optional, e.g., Am242M or Am242)
            """,
            re.VERBOSE,
        )
        match = re.search(pattern, item)
        if match:
            # Convert numeric parts to int for correct numerical sorting
            element = match.group(1)
            atomicWeight = int(match.group(2)) if match.group(2) else 0
            metastable = 1 if match.group(3) else 0
            return (atomicWeight, element, metastable)
        raise RuntimeError(f"Unknown isotope! - {item}")

    def _getAllNucs(self, nucsA: list[str], nucsB: list[str]) -> list[str]:
        """Return a list that contains all of the nuclides in nucsA and nucsB.

        Notes
        -----
        The returned list is sorted by :py:meth:`_sortKey`.
        """
        nucsToAdd = set(nucsA).union(set(nucsB))
        return sorted(nucsToAdd, key=self._sortKey)

    def _adjustMassParams(self):
        """Adjust massHmBOL and molesHmBOL on fromComp and toComp."""
        paramsToMove = (
            "massHmBOL",
            "molesHmBOL",
        )
        removalFrac = abs(self.deltaZTop) / self.fromComp.height
        for paramName in paramsToMove:
            if self.fromComp.p[paramName] is not None:
                amountMoved = removalFrac * self.fromComp.p[paramName]
                self.toComp.p[paramName] = self.toComp.p[paramName] + amountMoved
                self.fromComp.p[paramName] = self.fromComp.p[paramName] - amountMoved

    def _adjustNdensParams(self):
        """Adjust nHMAtBOL on toComp."""
        paramsToAdjust = ("nHMAtBOL",)
        fromFrac = abs(self.deltaZTop) / self.toComp.height
        toFrac = 1.0 - fromFrac
        for paramName in paramsToAdjust:
            if self.fromComp.p[paramName] is not None:
                self.toComp.p[paramName] = self.toComp.p[paramName] * toFrac + self.fromComp.p[paramName] * fromFrac

    def _updateNumberDensityParameters(self, paramName: str):
        """Update some number density parameter.

        If one of the components :attr:`toComp` or :attr:`fromComp` does not have this parameter, no update will be
        performed. This can lead to loss of conservation but is consistent with the approach of performing mass
        redistribution between similar components.

        Performs a volume-weighted average between number density parameters:
        ``rho' = (rho_f * v_f + rho_t * v_t) / (v_f + v_t)`` where ``_f` is the "from" component and ``_t`` is the
        "to" component.

        Parameters
        ----------
        paramName
            Name of the parameter to update

        Returns
        -------
        bool
            If the update was performed.
        """
        fromData: typing.Optional[np.ndarray] = getattr(self.fromComp.p, paramName, None)
        toData: typing.Optional[np.ndarray] = getattr(self.toComp.p, paramName, None)

        if (fromData is None) != (toData is None):
            runLog.warning(
                f"Inconsistent {paramName} for {self.toComp} and {self.fromComp} in {self.assemblyName}. "
                f"Conservation of {paramName} is not ensured.",
                label=f"Conservation of c.p.{paramName} is not ensured",
            )
            return False
        # If we're here, we know either both have data or neither have data
        if fromData is None:
            return False
        # array * scalar gives us a new array, not a copy. So we can do in-place mutations later
        try:
            toData = toData * self.toCompVolume
            fromData = fromData * self.fromCompVolume
            toData += fromData
            toData /= self.newVolume
        except Exception:
            runLog.error(
                f"Error updating {paramName} on {self.assemblyName} : toComp={self.toComp} : fromComp={self.fromComp}\n"
                f"{fromData.shape=}\n{toData.shape=}"
            )

        self.toComp.p[paramName] = toData
        return True

    def _adjustPinNDens(self):
        """Update pin number density parameter.

        Returns
        -------
        bool
            If the update was performed.
        """
        return self._updateNumberDensityParameters("pinNDens")

    def _adjustDetailedNDens(self):
        """Update the detailed number density parameter.

        Returns
        -------
        bool
            If the update was performed.
        """
        return self._updateNumberDensityParameters("detailedNDens")
