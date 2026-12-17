# Changelog

## [1.7.0](https://github.com/equinor/interpretation-models/compare/v1.6.0...v1.7.0) (2026-12-17)


### Features

* **mapping:** added forgotten surface grid processing classes ([#76](https://github.com/equinor/interpretation-models/issues/76)) ([3553675](https://github.com/equinor/interpretation-models/commit/355367571ae02852330dfa38aba70903636cf785))
* **mapping:** remove `originator` argument ([#78](https://github.com/equinor/interpretation-models/issues/78)) ([752b820](https://github.com/equinor/interpretation-models/commit/752b820f76ac7687b6022b1b60dfcbe859d1fd99))

## [1.6.0](https://github.com/equinor/interpretation-models/compare/v1.5.0...v1.6.0) (2026-12-14)


### Features

* **mapping:** added specific exception type and error codes ([#74](https://github.com/equinor/interpretation-models/issues/74)) ([bb1f716](https://github.com/equinor/interpretation-models/commit/bb1f7166a555fc17670cb02fecc24ecbfcf4575a))

## [1.5.0](https://github.com/equinor/interpretation-models/compare/v1.4.0...v1.5.0) (2026-12-08)


### Features

* **mapping:** format and lint the source code ([#72](https://github.com/equinor/interpretation-models/issues/72)) ([a851cef](https://github.com/equinor/interpretation-models/commit/a851cefd804dbbfe3eea8d41459afaaac51f149d))

## [1.4.0](https://github.com/equinor/interpretation-models/compare/v1.3.0...v1.4.0) (2026-10-31)


### Features

* **mapping:** add source crs as an EPSG code ([#68](https://github.com/equinor/interpretation-models/issues/68)) ([06935fc](https://github.com/equinor/interpretation-models/commit/06935fc2a24637fd78e394c2b91e2f722de63ab4))

## [1.3.0](https://github.com/equinor/interpretation-models/compare/v1.2.0...v1.3.0) (2026-10-25)


### Features

* add mapping from `SurfaceGridRecord` to RESQML v2.0.1 models ([#67](https://github.com/equinor/interpretation-models/issues/67)) ([fabbfaa](https://github.com/equinor/interpretation-models/commit/fabbfaa9f6a72066ddacec701efa799fe195a94e))
* **tables:** added functionality to unflatten records ([#62](https://github.com/equinor/interpretation-models/issues/62)) ([de2e1e0](https://github.com/equinor/interpretation-models/commit/de2e1e0176377e33281daed6f4cbfcc3bc7d8961))

## [1.2.0](https://github.com/equinor/interpretation-models/compare/v1.1.1...v1.2.0) (2026-10-05)


### Features

* **models:** added new collection events ([#63](https://github.com/equinor/interpretation-models/issues/63)) ([d3f6893](https://github.com/equinor/interpretation-models/commit/d3f68935dbf9467da845176f998deadb14c3f2db))

## [1.1.1](https://github.com/equinor/interpretation-models/compare/v1.1.0...v1.1.1) (2026-07-01)


### Bug Fixes

* corrected logging statements to not use root logger ([#59](https://github.com/equinor/interpretation-models/issues/59)) ([b7f74b3](https://github.com/equinor/interpretation-models/commit/b7f74b3d4dc55427be4cdd29d3b71e7df4ee8950))

## [1.1.0](https://github.com/equinor/interpretation-models/compare/v1.0.0...v1.1.0) (2026-07-01)


### Features

* added logging statements ([#57](https://github.com/equinor/interpretation-models/issues/57)) ([2a97a0a](https://github.com/equinor/interpretation-models/commit/2a97a0a4b2927caa0dbd6e2e868246c6186fc1c4))

## [1.0.0](https://github.com/equinor/interpretation-models/compare/v0.8.0...v1.0.0) (2026-06-30)


### ⚠ BREAKING CHANGES

* top-level imports have moved under the interpretation_models namespace. Update imports and reinstall:
    - from models import ... -> from interpretation_models.models import ...
    - from mappers import ... -> from interpretation_models.mappers import
    ...
    - from tables import ... -> from interpretation_models.tables import ...
    - from schemas import ... -> from interpretation_models.schemas import
    ...

### Code Refactoring

* nest all modules under the 'interpretation_models' package ([#54](https://github.com/equinor/interpretation-models/issues/54)) ([c444ef8](https://github.com/equinor/interpretation-models/commit/c444ef803f253c4fdab42b9b82982e1f1f2e658d))

## [0.8.0](https://github.com/equinor/interpretation-models/compare/v0.7.0...v0.8.0) (2026-06-16)


### Features

* updates to models, mappers and schemas ([#51](https://github.com/equinor/interpretation-models/issues/51)) ([015fa94](https://github.com/equinor/interpretation-models/commit/015fa9471e83cc49cee1b81cf5d05d42f94b07a3))


### Documentation

* documentation for executing the schema generator tool ([#47](https://github.com/equinor/interpretation-models/issues/47)) ([805b328](https://github.com/equinor/interpretation-models/commit/805b328421bafca70294929e644e869225211476))

## [0.7.0](https://github.com/equinor/interpretation-models/compare/v0.6.0...v0.7.0) (2026-06-02)


### Features

* remove local timestamp columns ([#45](https://github.com/equinor/interpretation-models/issues/45)) ([8e29857](https://github.com/equinor/interpretation-models/commit/8e298575a574bc07615d67778e80cc081af56c6a))

## [0.6.0](https://github.com/equinor/interpretation-models/compare/v0.5.1...v0.6.0) (2026-05-24)


### Features

* add type prefix to ids in SurfaceGrid and Collection ([c08c46c](https://github.com/equinor/interpretation-models/commit/c08c46caceb5549f7fe0488cf89763a260e246a4))
* link activity directly to collection and object ([693deca](https://github.com/equinor/interpretation-models/commit/693deca27beaecbdb60fbf617cf8cd4d3a7214a4))
* restructure models, mappers, tests, and expose a public API for models and mappers ([0f899b0](https://github.com/equinor/interpretation-models/commit/0f899b01ed47c9c05b2cfc687f697c64e0519eed))


### Bug Fixes

* consistency in source id if native_uid is null from DSIS ([#43](https://github.com/equinor/interpretation-models/issues/43)) ([4946dba](https://github.com/equinor/interpretation-models/commit/4946dba5a9839e23710c3b6238579ffa3d85da8c))
* source id for collection should be OW native id ([0e51bd4](https://github.com/equinor/interpretation-models/commit/0e51bd478c30d9e12e3b1dd40779010e77fb8a40))

## [0.5.1](https://github.com/equinor/interpretation-models/compare/v0.5.0...v0.5.1) (2026-05-21)


### Bug Fixes

* fixed a casing issue for collection.js in github ([#39](https://github.com/equinor/interpretation-models/issues/39)) ([e678cf6](https://github.com/equinor/interpretation-models/commit/e678cf6aa7c58b99c4b269c656fdb53e0cb639ee))

## [0.5.0](https://github.com/equinor/interpretation-models/compare/v0.4.1...v0.5.0) (2026-05-19)


### Features

* localize source dates ([d30248a](https://github.com/equinor/interpretation-models/commit/d30248a0872114f042b2f5b32d020f2615384940))
* rename enum key/value for schema table names ([#36](https://github.com/equinor/interpretation-models/issues/36)) ([a9f34dc](https://github.com/equinor/interpretation-models/commit/a9f34dc3ea8dc5134c0f3f36ec5e8632b1700d08))
* schema name enum value used as single source of truth ([#33](https://github.com/equinor/interpretation-models/issues/33)) ([0b66f3a](https://github.com/equinor/interpretation-models/commit/0b66f3a979303b462aa3a7318edbfa473b4d1f9a))

## [0.4.1](https://github.com/equinor/interpretation-models/compare/v0.4.0...v0.4.1) (2026-05-12)


### Bug Fixes

* rename CollectionItemActivity ([#29](https://github.com/equinor/interpretation-models/issues/29)) ([c49b0a9](https://github.com/equinor/interpretation-models/commit/c49b0a97f31a2fe9012f4b94ab48385cd3a818be))

## [0.4.0](https://github.com/equinor/interpretation-models/compare/v0.3.0...v0.4.0) (2026-05-12)


### Features

* add a surrogate key to CollectionItem ([#23](https://github.com/equinor/interpretation-models/issues/23)) ([a0bafaf](https://github.com/equinor/interpretation-models/commit/a0bafaffa5876e68fdcb93647e7032bcbc8bbfd3))
* update CollectionItem OW source metadata ([#26](https://github.com/equinor/interpretation-models/issues/26)) ([e236a89](https://github.com/equinor/interpretation-models/commit/e236a89d37930d5249f1fc81f233f429f9ab5b02))
* autogeneration of schema version 1 ([2766333](https://github.com/equinor/interpretation-models/commit/27663339f454124fe53bd18dce5a942825cd8d81))
* schema management with registry and versioning ([ac84d2b](https://github.com/equinor/interpretation-models/commit/ac84d2b1fadf6cc6a46b4425f0d74c3b2ef40e37))

### Internal

* copilot agent configuration for schema management ([8fcc2d5](https://github.com/equinor/interpretation-models/commit/8fcc2d5d5bf19bdee76684c7a9f31c6ea73160fd))
* ignore file for vscode settings ([152c4c3](https://github.com/equinor/interpretation-models/commit/152c4c3a9b34d399f8bfa782b93a78641983a650))
* remove older generated JSON schema files ([b245603](https://github.com/equinor/interpretation-models/commit/b24560375ad1fae25a64d615035f1f1b56ce8b60))


## [0.3.0](https://github.com/equinor/interpretation-models/compare/v0.2.0...v0.3.0) (2026-04-28)


### Features

* id generation and timezone conversion ([d4708f6](https://github.com/equinor/interpretation-models/commit/d4708f6d47267f587562318a9105ba4d9a77601b))
* support for Collection and CollectionItems models and mappers ([1d546bf](https://github.com/equinor/interpretation-models/commit/1d546bf70c78abc9f50eda9ae6417fffe6a37dad))
* support for generating table schemas based on the models ([28b68d5](https://github.com/equinor/interpretation-models/commit/28b68d580772e2c7edbde50dacb82a4e5c5120b7))


### Documentation

* describe the behaviour of table schema generation ([ac47ffc](https://github.com/equinor/interpretation-models/commit/ac47ffc7c650b28abb017cd0011bd4ab40f9f75a))

## [0.2.0](https://github.com/equinor/interpretation-models/compare/v0.1.0...v0.2.0) (2026-04-24)


### Features

* update models and mappers to reflect design guidelines ([5b7b1db](https://github.com/equinor/interpretation-models/commit/5b7b1db290c0a824fcae993b83827e0df57aeae0))


### Documentation

* document repo design, intention, and models ([c163e18](https://github.com/equinor/interpretation-models/commit/c163e1811e9d83780cf0805ac52bdf2f68ccb5d9))
* improvement to the rows/cols explaining ([4148c63](https://github.com/equinor/interpretation-models/commit/4148c6343d1f865886315a62e30d1bad01d8b7a8))

## 0.1.0 (2026-04-10)


### Features

* add models for interpretation, surface, ++ ([#1](https://github.com/equinor/interpretation-models/issues/1)) ([2b3e597](https://github.com/equinor/interpretation-models/commit/2b3e597ca6c1043c07f28703ff067f745cf2b707))
* add PyPI publish job to release workflow ([0607e94](https://github.com/equinor/interpretation-models/commit/0607e940e37f85c2a3db7d14a9b7969cd83d3afa))
* add release workflow for automated deployment ([7b3cb60](https://github.com/equinor/interpretation-models/commit/7b3cb602cb1ae10736d14459b5529258cb66163b))
* add release workflow for automated deployment ([fddbf0a](https://github.com/equinor/interpretation-models/commit/fddbf0af7c060de79210d05842041e8bcc66a481))
