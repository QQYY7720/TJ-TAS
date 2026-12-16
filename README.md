# TJ-TAS

## Tongji Tunnel Analytical Solver
同济隧道解析求解软件

![License](https://img.shields.io/badge/License-MIT-blue.svg)
![Language](https://img.shields.io/badge/Language-Python-blue.svg)
![Institution](https://img.shields.io/badge/Institution-Tongji%20University-darkred.svg)

## Overview

TJ-TAS (Tongji Tunnel Analytical Solver) is an open-source
research software package developed at Tongji University
for analytical modelling of tunnel mechanical responses.

The current version implements an analytical
viscoelastic–plastic solution for circular tunnels under
non-hydrostatic in situ stresses, integrating forward
analysis, full-field visualization and inverse
identification of rock viscosities from monitoring data.

## Authors

- **Qian Liu (刘倩)**
- **Hua-Ning Wang (王华宁)**

School of Aerospace Engineering and Applied Mechanics,
Tongji University, Shanghai, China.

## Key Features

### Analytical Forward Analysis

- Non-hydrostatic in situ stresses
- Viscoelastic–plastic rock behaviour
- Burgers constitutive model
- Unified strength criterion
- Non-associated plastic flow
- Noncircular plastic-region geometry

### Full-field Visualization

- Time-dependent tunnel convergence
- Radial and circumferential displacement fields
- Stress distributions
- Viscoelastic–plastic interface
- Spatial and temporal response visualization

### Inverse Analysis

- Monitoring-based viscosity identification
- Maxwell viscosity identification
- Kelvin viscosity identification
- Efficient parameter identification based on
  spatial–temporal separation

## Analytical Framework

The analytical framework combines complex potentials,
conformal mapping and a two-dimensional Chebyshev–Fourier
tensor-product collocation method.

The separation of spatial and temporal responses enables
efficient evaluation of time-dependent displacements
without numerical time stepping.

## Download and Installation

The source code, executable package, user documentation
and benchmark examples will be provided in this repository.

## Associated Publication

Time-dependent response of deep circular tunnels under
non-hydrostatic stresses: From analytical solutions to
TJ-TAS software.

Publication details and DOI will be updated when available.

## Citation

Please cite TJ-TAS and its associated publication when
using this software in academic research.

Formal software citation information will be provided
upon release.

## Scope and Limitations

The current analytical model is formulated for unsupported
circular tunnels under plane-strain and small-deformation
conditions, with a fixed viscoelastic–plastic interface.

TJ-TAS is intended for research and educational purposes.
Engineering applications require independent verification.

## License

Released under the MIT License.

Copyright (c) 2026 Qian Liu.
