# Third-party dependency notices

The Community Edition does not vendor third-party source, JavaScript bundles or model weights. The locally resolved Python packages and their package metadata report:

Primary license examples checked: [FastAPI MIT](https://github.com/fastapi/fastapi/blob/master/LICENSE), [HTTPX BSD-3-Clause](https://github.com/encode/httpx/blob/master/LICENSE.md), [Uvicorn BSD-3-Clause](https://github.com/Kludex/uvicorn/blob/main/LICENSE.md), [Pydantic MIT](https://github.com/pydantic/pydantic/blob/main/LICENSE), [typing-extensions PSF-2.0](https://github.com/python/typing_extensions/blob/main/LICENSE), [OpenTelemetry API Apache-2.0](https://github.com/open-telemetry/opentelemetry-python/blob/main/opentelemetry-api/LICENSE), and [certifi MPL-2.0](https://github.com/certifi/python-certifi/blob/master/LICENSE).

| Package | Version inspected | License expression |
| --- | --- | --- |
| FastAPI | 0.165.0 | MIT |
| Uvicorn | 0.55.0 | BSD-3-Clause |
| HTTPX | 0.29.0 | BSD-3-Clause |
| Pydantic | 2.14.4 | MIT |
| Starlette | 1.10.0 | BSD-3-Clause |
| AnyIO | 4.16.0 | MIT |
| HTTPCore | 1.0.9 | BSD-3-Clause |
| h11 | 0.16.0 | MIT |
| typing-extensions | 4.16.0 | PSF-2.0 |
| annotated-types | 0.8.0 | MIT |
| pydantic-core | 2.50.5 | MIT |
| typing-inspection | 0.4.5 | MIT |
| annotated-doc | 0.0.7 | MIT |
| opentelemetry-api | 1.45.2 | Apache-2.0 |
| idna | 3.20 | BSD-3-Clause |
| certifi | 2026.11.20 | MPL-2.0 |
| click | 8.5.1 | BSD-3-Clause |

Developer checks: pytest 9.2.0 and Ruff 0.17.6 report MIT; coverage 7.18.0 reports Apache-2.0. Optional browser smoke used Playwright Python 1.65.2 (Apache-2.0) and an existing local Chrome installation; neither is a runtime package dependency. MIT and BSD distributions require retention of their copyright and permission/condition notices when redistributed; typing-extensions carries PSF-2.0 notices. Certifi reports MPL-2.0, which requires retaining its license and source availability for modified covered files if bundled. The package manager installs each distribution's own license files. This source release does not vendor or bundle those packages. A future binary or vendored distribution must include the exact required notices and receive a new review. Recheck licenses if the dependency resolution changes.
