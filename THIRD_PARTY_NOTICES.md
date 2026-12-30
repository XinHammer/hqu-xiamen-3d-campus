# Third-Party Notices

This repository (`hqu-xiamen-3d-campus`) incorporates or references the following third-party software, fonts, textures, and open geographic data. Project source code is licensed under the [MIT License](./LICENSE), and original non-code 3D assets are licensed under [CC BY-NC 4.0](./LICENSE-ASSETS), except where a separate third-party license listed below applies.

---

## 1. Google Draco (Runtime Decoder)

- **Component / Paths**: `web/public/draco/draco_decoder.js`, `web/public/draco/draco_decoder.wasm`, `web/public/draco/draco_wasm_wrapper.js`
  *(Note: the unused `draco_encoder.js` is not required by the Web frontend and has been removed.)*
- **Upstream**: <https://github.com/google/draco>
- **License**: **Apache License 2.0** — <https://www.apache.org/licenses/LICENSE-2.0>
- **Copyright & Attribution Notice**:

```text
Copyright 2016 The Draco Authors.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
```

---

## 2. Noto Sans SC / Source Han Sans (CJK Font)

- **Component / Path**: `NotoSansSC-VF.ttf` *(distributed only inside the GitHub Releases Colab archive `hqu-v126-colab-bundle.zip`, not committed to this Git repository)*
- **License Notice File**: [`blender/v126_Noto_OFL.txt`](./blender/v126_Noto_OFL.txt)
- **License**: **SIL Open Font License 1.1** — <https://openfontlicense.org/open-font-license-official-text/>
- **Copyright**: `© 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'.` (See `blender/v126_Noto_OFL.txt` for the full license text.)

---

## 3. Poly Haven Textures & HDRIs

- **Component / Manifest**: [`blender/data/polyhaven_manifest.json`](./blender/data/polyhaven_manifest.json) *(downloaded at runtime in Google Colab; raw textures and HDRIs are not committed to this Git repository)*
- **Upstream**: <https://polyhaven.com/>
- **License**: **CC0 1.0 Universal (Public Domain Dedication)** — <https://creativecommons.org/publicdomain/zero/1.0/>

---

## 4. OpenStreetMap-Derived Campus Geometry

- **Component / Paths**:
  - `web/public/data/campus.json`
  - `web/public/data/plazas.json`
  - `web/public/data/south_gate_osm_exact.json`
- **Upstream**: <https://www.openstreetmap.org/>
- **License**: **Open Database License (ODbL) 1.0** — <https://opendatacommons.org/licenses/odbl/1-0/>
- **Attribution**: `© OpenStreetMap contributors`
- **Scope Note**: These OpenStreetMap-derived JSON files are **excluded from CC BY-NC 4.0** (no NonCommercial restriction applies to them) and remain governed solely by ODbL 1.0. See [`LICENSE-ASSETS`](./LICENSE-ASSETS) for details.

---

## 5. Web Frontend npm Dependencies

- **Manifest**: [`web/package.json`](./web/package.json) and [`web/package-lock.json`](./web/package-lock.json)
- **Primary Dependencies**:
  - `three` (`0.174.0`) — MIT
  - `@types/three` (`0.174.0`) — MIT
  - `vite` (`6.4.6`) — MIT
  - `gltfpack` (`1.3.0`) — MIT
  - `typescript` (`5.9.3`) — Apache-2.0
- **Full Resolved Lockfile License Summary** (74 packages in `web/package-lock.json`):
  - **MIT** (70 packages)
  - **BSD-3-Clause** (2 packages)
  - **ISC** (1 package)
  - **Apache-2.0** (1 package)

*(All transitive dependency licenses are permissive — MIT, BSD-3-Clause, ISC, or Apache-2.0 — and are included in each package's own distribution when installed via npm.)*

---

## 6. Third-Party Imagery Reference Disclaimer

Public street-view and satellite imagery (such as Baidu Street View, Esri, and Amap/AutoNavi) were consulted solely as visual reference during modeling to verify building proportions and facade forms. Neither this repository nor any companion GitHub Release archive contains or redistributes raw pixel imagery from those third-party platforms.
