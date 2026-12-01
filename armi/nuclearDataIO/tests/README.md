## Regenerating MC2 Outputs for Nuclear Data IO Unit Tests

Certain ecosystem changes (materials, physics executable updates, etc) may warrant the need for files that some unit
tests depend on to be updated.

Files used in unit tests exist at the following paths:
- `armi/nuclearDataIO/tests/fixtures`
- `armi/nuclearDataIO/cccc/tests/fixtures`

These files can be regenerated from the various MC2v3 input files in
`armi/nuclearDataIO/tests/library-file-generation`. The input files will need to be run with the MC2v3 executable
on your system, and may require editing to point to data files on your system. We recommend using
MC2v3 version 3.2.6 or greater.

### ISOTXS, GAMISO, and PMATRX file generation
Applicable input files:
- `AA.inp`
- `AB.inp`

1. Copy the file to a working directory
2. Open the file and edit the `c_mcclibdir` and `c_gammalibdir` variables to be valid paths to the MC2 base and gamma libraries on your machine.
3. Run MC2 with the input file
4. The generated files should be renamed as follows:
   1.  `ISOTXS.merged` -> `ISO{INPUT_PREFIX}`
   2.  `GAMISO.merged` -> `{INPUT_PREFIX}.gamiso`
   3.  `PMATRX.merged` -> `{INPUT_PREFIX}.pmatrx`

   `INPUT_PREFIX` is the part of the input file before `.inp`. These renamed files may
then replace the ones in `armi/nuclearDataIO/tests/fixtures/`
For `AA.inp` only: `output.flux_ufg` should be renamed to `AA.flux_ufg` and replace the file in `armi/nuclearDataIO/tests/fixtures/`

   4. For `AA.inp` _only_: `output.flux_ufg` should be renamed to `AA.flux_ufg` and replace the file in `armi/nuclearDataIO/tests/fixtures/`

### Combining ISOTXS, GAMISO, and PMATRX files
Applicable input files:
- `combined-AA-AB.inp`
- `combined-and-lumped-AA-AB.inp`

1. Copy the file to a working directory.
2. Copy the binary files created in the previous step a directory level up from the working directory
   1. `ISOAA` and `ISOAB` for ISOTXS combination
   2. `AA.gamiso` and `AB.gamiso` for GAMISO combination
   3. `AA.pmatrx` and `AB.pmatrx` for PMATRX combination
3. Creating each combined binary file has slightly different steps
   1. ISOTXS combination
      1. Execute the input as is
      2. Rename `ISOTXS.merged` to `{INPUT_PREFIX}.isotxs`
   2. GAMISO combination
      1. Replace `c_isotxs_file = "../ISOAA" "../ISOAB"` with `c_isotxs_file = "../AA.gamiso" "../AB.gamiso"`
      2. Execute the modified input
      3. Rename `ISOTXS.merged` to `{INPUT_PREFIX}.gamiso`.
   3. PMATRX combination
      1. Make the following edits:
         1. Replace `c_isotxs_conversion = bin2asc` with `c_pmatrx_conversion = bin2asc`
         2. Replace `_isotxs_file = "../ISOAA" "../ISOAB"` with `c_pmatrx_file = "../AA.pmatrx" "../AB.pmatrx"`
         3. Add a line to the `$output` block: `l_pmatrx_ascii = T`
      2. Execute the modified input
      3. Rename `PMATRX.merged` to `{INPUT_PREFIX}.pmatrx`.

### Delayed neutron library generation
Applicable input files:
- `mc2v3-dlayxs.inp`

1. Copy the file to a working directory
2. Open the file and edit the `c_mcclibdir` variable to be a valid path to a ENDF/B-VII.0 MC2-3 library on your machine
  1. This input file contains elemental vanadium and zinc, which means this input can only be run with MC2-3's ENDF/B-VII.0 library
3. Run MC2 with the input file
4. The generated `DLAYXS` file should be renamed to `mc2v3.dlayxs` and replace the one in
   `armi/nuclearDataIO/cccc/tests/fixtures/`
