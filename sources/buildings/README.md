# School model sources and limits

Rebuilt 21 December 2026 as detailed models with recessed windows, frames, materials, grounds and trees. Every volume and opening is written out by hand in `scripts/buildings/`, one file per school.

These are source-based exterior reconstructions, **not verified 1:1 architectural models**. No measured façade drawings, complete plans, interior surveys, or comprehensive photo sets were found. The output uses metres but metre units do not imply survey accuracy for every detail.

## Justinus-Kerner-Gymnasium Weinsberg

Address: Rossäckerstraße 11, 74189 Weinsberg. Confirmed by [the school](https://www.jkg-weinsberg.de/de/info/kontakt).

- Official shell: LGL Baden-Württemberg LoD2, 2026 delivery, building `DEBW_0010002KUag`, named `Justinus - Kerner - Gymnansium` in the source. Retained as `jkg-selected.gml`.
- Source archive: https://opengeodata.lgl-bw.de/data/lod2/LoD2_32_519_5442_2_bw.zip
- Seven separate roof surfaces are retained with their source heights and exact polygon coordinates. The school shell spans approximately 94.03 × 85.17 metres; maximum height relative to source ground is 14.75 metres.
- Roof equipment, solar panels, paths and trees were placed from the official LGL aerial image (DOP20). Tree species, crown sizes and heights are estimates.
- Façade reference: [school courtyard photograph](https://jkg-weinsberg.de/_Resources/Persistent/f/9/f/1/f9f103fc7dc35bbf12e3479e2046036f0f99cafb/IMG_0324.jpg). Window bands, mullions and transoms are interpreted, not a measured opening inventory. Hidden façades remain generalized.

## Kaufmännische Schule Öhringen

Address: Austraße 21, 74613 Öhringen. Confirmed by [the school](https://www.ksoe.de/).

- Official shell: LGL Baden-Württemberg LoD2, 2026 delivery, building `DEBW_0010004HBJA`, named `Kaufmännische Berufsschule`. Retained as `ksoe-selected.gml`.
- Source archive: https://opengeodata.lgl-bw.de/data/lod2/LoD2_32_535_5450_2_bw.zip
- The detailed circular façade footprint comes directly from the survey. The supplied LoD2 shell is flat-roofed, height 11.97 metres; it does not capture the complex upper roof or open ground-floor undercroft.
- [Architectural record and photographs, Architektenkammer Baden-Württemberg](https://www.akbw.de/baukultur/beispielhaftes-bauen/datenbank-beispielhaftes-bauen/beispielhaftes-bauen/objekt/kaufmaennische-schule-mit-sporthalle-277).
- [Current school façade photograph](https://www.ksoe.de/images/IMG_6145.JPG).
- Terrain: LGL DGM1 (2024), reduced to a 2 m grid in centimetres above the school's ground level. Retained as `ksoe-ground.csv`. Source: https://opengeodata.lgl-bw.de/data/dgm/dgm1_32_535_5450_2_bw.zip
- Heights of the leaning concrete wall, stair tower, hall roof, sports hall, roof equipment and trees were read from the LGL surface model DOM1 (2024). Source: https://opengeodata.lgl-bw.de/data/dom1/dom1_32_535_5450_2_bw.zip
- The courtyard side follows the photographs in the architectural record: window bands, painted corridor walls (Erich Wiesner), stair tower with its flights, foot and column, open passage. The order of the wall colours is approximate.
- The architects describe the sloping concrete wall, glass stairway and triangular roof on their [project page](http://web.archive.org/web/20240806120112/https://www.behnisch-partner.de/projects/educational-buildings/professional-school-of-economics). No drawings were found.
- No photograph of the northern end of the ring was found; it is glazed like the southern end. Support columns, sunshades and parapets are approximate. Paths, planted roof and tree positions come from the official LGL aerial image (DOP20).

## Rossall School

Address: Broadway, Fleetwood, Lancashire FY7 8JW. [Official location page](https://www.rossall.org.uk/location).

- Footprints: © OpenStreetMap contributors. Retained API response: `rossall-osm.json`. Retrieved from https://api.openstreetmap.org/api/0.6/map.json?bbox=-3.048,53.8948,-3.043,53.8970
- Modelled: the main square with its gatehouse, the central building and directly adjoining ranges. The former chapel in the middle of the square, the dining hall and the small buildings east of the square are included, as are the School Chapel to the south and the brick range attached to it. The northern buildings, modern campus and playing fields are not.
- Actual roof elevations: 1m DSM and DTM from Barbedo et al. (2026), *Merged LiDAR based Digital Terrain Model (DTM) and Digital Surface Model (DSM) for England and Wales*, NERC EDS Environmental Information Data Centre. https://doi.org/10.5285/34443359-64c0-4909-9f27-bb5d47f1153f
- Data originated from Environment Agency surveys collected no later than 2022; publication in 2026 is not a 2026 site survey. The two retained TIFFs are small spatial subsets of the cloud-optimized national files, in EPSG:27700.
- The source TIFF integer elevations lack explicit scale metadata. Division by 1000 is used, consistent with millimetre values and local ground elevations of approximately 4–11 metres. This scale interpretation is a remaining verification limitation.
- Each range is a gabled volume whose ridge line, width, eave and ridge height were read by hand from the 1m surface model and footprints. The volumes are listed in `scripts/buildings/rossall.py`. The script does not read the raster or footprint files at build time.
- Entrance turret coordinates and peaks are matched to local LiDAR maxima. Turret profiles, cross gables, dormers, chimneys, flat annexes, windows, lawns and trees are approximate and interpreted from the aerial photograph.
- [Official aerial photograph](https://images.squarespace-cdn.com/content/v1/674e026f2e3d592ae64503b6/1736167252360-0AUW7MIEZ69HLOAL17QO/Copy-of-Rossall-Drone-Still-G2-1-1024x576.jpg).
- Court side of the west range: central gable, two canted bays, chimneys and dormers are placed from 1 m LiDAR rows and the [high-resolution aerial](https://www.rossall.org.uk/hubfs/website/images/Rossall-campus.webp); sizes of windows and mouldings are estimates. The bay detail follows [this photograph](https://www.rossall.org.uk/hubfs/website/images/Rossall_se_boarding.webp).
- Gatehouse: proportions and ornament of the turrets, oriel and arch are measured by eye from the [front photograph](https://www.rossall.org.uk/hubfs/Campus%20Imagery/Rossall%20Archway%20-%20Drone.jpg), positions and heights from the LiDAR.
- School Chapel (`scripts/buildings/rossall_chapel.py`): plan, ridges and eaves from the LiDAR rows; bays, tracery, buttresses, bell tower and colours by eye from Geograph photographs on [Wikimedia Commons](https://commons.wikimedia.org/wiki/Category:St._John_the_Baptist%27s_Chapel,_Rossall_School) (CC BY-SA 2.0, used as reference only, not redistributed). Moulding sizes, stone coursing and the spire tip are estimates.
- Dining hall (`scripts/buildings/rossall_hall.py`): plan and heights from the LiDAR rows; the fronts follow a [Geograph photograph](https://www.geograph.org.uk/photo/382014) (CC BY-SA 2.0, reference only, not redistributed). The clock tower is missing from the surface model, so its place and height are fitted from the aerial photograph. The west side, window spacing on the long sides, corridor openings and flag size are estimates.
- [Official campus map](https://www.rossall.org.uk/s/Rossall-Map.pdf).
- [Historic England north range description](https://historicengland.org.uk/listing/the-list/list-entry/1072423), [west range](https://historicengland.org.uk/listing/the-list/list-entry/1072425), [chapel](https://historicengland.org.uk/listing/the-list/list-entry/1362162).

## Attribution and licensing

German shells, elevation models and aerial images: © Landesamt für Geoinformation und Landentwicklung Baden-Württemberg (LGL), 2026. [Datenlizenz Deutschland – Namensnennung – Version 2.0](https://www.govdata.de/dl-de/by-2-0). Sources transformed into local coordinates, triangulated, and supplemented with interpreted details. [LGL open-data information](https://www.lgl-bw.de/Produkte/Open-Data/).

Rossall footprints: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Derived footprint/geometry data is available with the retained source and rebuild script under the same database licence.

Elevation data: Environment Agency and UK Centre for Ecology & Hydrology / NERC EIDC, [Open Government Licence 3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Citation: Barbedo, R.; Chambers, L.; Tso, C.M.; Cooper, H.; Smith, R.; Barr, A.; Samreen, F.; Brown, M.; Rudd, A.; Fry, M. (2026). DOI above.

Photographs were consulted as references and are not bundled or redistributed in the site. They retain their respective owners' rights.

## Rebuilding

Install Python dependencies from `scripts/buildings/requirements.txt`, then run `python scripts/buildings/rebuild.py`. All retained inputs are local; rebuilding needs no external services. Generated meshes live in `src/assets/models/`; each `.bin` is gzip with a JSON header (materials, trees) followed by 16-bit coordinates in centimetres, grouped by material. The renderer fetches assets independently and does not bundle them into the application JavaScript.
