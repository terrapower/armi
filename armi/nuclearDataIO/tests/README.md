## Regenerating MC2 Outputs for Nuclear Data IO Unit Tests

Certain ecosystem changes (materials, physics executable updates, etc) may warrant the need for files that some unit
tests depend on to be updated.

There are several output files in `armi/nuclearDataIO/tests/fixtures` and one in
`armi/nuclearDataIO/cccc/tests/fixtures` that can be regenerated from the various MC2v3 inputs files in
`armi/nuclearDataIO/tests/library-file-generation`. The input files will need to be run with the MC2v3 executable
on your system, and may require editing to point to data files on your system.

### ISOTXS, GAMISO, and PMATRX file generation

Applicable input files:
- `AA.inp`
- `AB.inp`

1. Copy the file to a working directory
2. Open the file and edit the `c_mcclibdir` and `c_gammalibdir` variables to be valid paths to the MC2 base and gamma libraries on your machine.
3. Run MC2 with the input file
4. The generated `ISOTXS.merged`, `GAMISO.merged`, and `PMATRX.merged` files should be renamed to `ISO{INPUT_PREFIX}`, `{INPUT_PREFIX}.gamiso`, and
   `{INPUT_PREFIX}.pmatrx`, where `INPUT_PREFIX` is the part of the input file before `.inp`. These renamed files may
   then replace the ones in `armi/nuclearDataIO/tests/fixtures/`
4. For `AA.inp` _only_: `output.flux_ufg` should be renamed to `AA.flux_ufg` and replace the file in `armi/nuclearDataIO/tests/fixtures/`

### Combining ISOTXS, GAMISO, and PMATRX files

Applicable input files:
- `combined-AA-AB.inp`
- `combined-and-lumped-AA-AB.inp`

1. Copy the file to a working directory. You will need the binary files created in the previous step stored a directory up (e.g. `ISOAA` and `ISOAB` for ISOTXS combination, `AA.gamiso` and `AB.gamiso` for GAMISO combination, `AA.pmatrx` and `AB.pmatrx` for PMATRX combination).
  1a. To combine the ISOTXS files, run the file as is. Rename `ISOTXS.merged` to `{INPUT_PREFIX}.isotxs` where `INPUT_PREFIX` is the part of the input file before `.inp`.
  1b. To combine the GAMISO files, replace `c_isotxs_file = "../ISOAA" "../ISOAB"` with `c_isotxs_file = "../AA.gamiso" "../AB.gamiso"`.  Execute the modified input. Rename `ISOTXS.merged` to `{INPUT_PREFIX}.gamiso`.
  1c. To combine the PMATRX files, replace `c_isotxs_conversion = bin2asc` with `c_pmatrx_conversion = bin2asc`, `_isotxs_file = "../ISOAA" "../ISOAB"` with `c_pmatrx_file = "../AA.pmatrx" "../AB.pmatrx"`, and add a line to the `$output` block: `l_pmatrx_ascii = T`. Execute the modified input. Rename `PMATRX.merged` to `{INPUT_PREFIX}.pmatrx`.
2. Run MC2 with the input file.
3. The generated `ISOTXS.merged`, `GAMISO.merged`, or `PMATRX.merged` files should be renamed to `{INPUT_PREFIX}.isotxs`, `{INPUT_PREFIX}.gamiso`, or 
   `{INPUT_PREFIX}.pmatrx`, where `INPUT_PREFIX` is the part of the input file before `.inp`. These renamed files may
   then replace the ones in `armi/nuclearDataIO/tests/fixtures/`


### Delayed neutron library generation
Applicable input files:
- `mc2v3-dlayxs.inp`

1. Copy the file to a working directory
2. Open the file and edit the `c_mcclibdir` variable to be a valid path to the MC2 base library on your machine.
3. Run MC2 with the input file
4. The generated `DLAYXS` file should be renamed to `mc2v3.dlayxs` and replace the one in
   `armi/nuclearDataIO/cccc/tests/fixtures/`
