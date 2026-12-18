import json
import pathlib
from collections.abc import Sequence
import math
import random
import string
import pytest
import numpy as np
import uuid
from dsis_model_sdk.models.common import SurfaceGrid
from interpretation_models.mappers import (
    surface_grid_record_to_resqml,
    surfacegrid_from_ow,
    HorizontalCRSInfo,
    VerticalCRSInfo,
    SurfaceGridProcessingError,
    SurfaceGridErrorCode,
)
import datetime
from interpretation_models.models import (
    SurfaceGridRecord,
    GridGeometry,
    InterpretationSourceMetadata,
)
from interpretation_models.tables import unflatten_record


@pytest.fixture
def surface_grid_record(source_context, processing_metadata) -> SurfaceGridRecord:
    record_path = (
        pathlib.Path("tests")
        / "mappers"
        / "openworks"
        / "data"
        / "surfacegrid_volve_public.json"
    )
    record = json.loads(record_path.read_text(encoding="utf-8"))
    surface_grid = SurfaceGrid.model_validate(record)
    return surfacegrid_from_ow(surface_grid, source_context, processing_metadata)


def get_test_horizontal_crs_info() -> HorizontalCRSInfo:
    return HorizontalCRSInfo(
        record_id="data-partition:reference-data--CoordinateSystemReference:1.2.0:123456",
        code_space="Equinor",
        code_as_number=123456567,
        crs_type="BoundCRS",
        horizontal_units="data-partition:reference-data--UnitOfMeasure:m:",
        source_crs_authority="EPSG",
        source_crs_code=1234,
    )


def get_invalid_horizontal_crs_type() -> HorizontalCRSInfo:
    return HorizontalCRSInfo(
        record_id="data-partition:reference-data--CoordinateSystemReference:1.2.0:123456",
        code_space="Equinor",
        code_as_number=123456567,
        crs_type="VerticalCRS",
        horizontal_units="data-partition:reference-data--UnitOfMeasure:m:",
        source_crs_authority="EPSG",
        source_crs_code=1234,
    )


def get_invalid_horizontal_crs_units() -> HorizontalCRSInfo:
    return HorizontalCRSInfo(
        record_id="data-partition:reference-data--CoordinateSystemReference:1.2.0:123456",
        code_space="Equinor",
        code_as_number=123456567,
        crs_type="BoundCRS",
        horizontal_units=get_random_string(),
        source_crs_authority="EPSG",
        source_crs_code=1234,
    )


def get_missing_horizontal_crs_units() -> HorizontalCRSInfo:
    return HorizontalCRSInfo(
        record_id="data-partition:reference-data--CoordinateSystemReference:1.2.0:123456",
        code_space="Equinor",
        code_as_number=123456567,
        crs_type="BoundCRS",
        horizontal_units=None,
        source_crs_authority="EPSG",
        source_crs_code=1234,
    )


def get_invalid_horizontal_epsg_code() -> HorizontalCRSInfo:
    return HorizontalCRSInfo(
        record_id="data-partition:reference-data--CoordinateSystemReference:1.2.0:123456",
        code_space="Equinor",
        code_as_number=123456567,
        crs_type="BoundCRS",
        horizontal_units="data-partition:reference-data--UnitOfMeasure:m:",
        source_crs_authority="EPSG",
        source_crs_code=12345678,
    )


def get_invalid_horizontal_epsg_code_projected_crs() -> HorizontalCRSInfo:
    return HorizontalCRSInfo(
        record_id="data-partition:reference-data--CoordinateSystemReference:1.2.0:123456",
        code_space="EPSG",
        code_as_number=123456567,
        crs_type="ProjectedCRS",
        horizontal_units="data-partition:reference-data--UnitOfMeasure:m:",
        source_crs_authority=None,
        source_crs_code=None,
    )


def get_test_vertical_crs_info() -> VerticalCRSInfo:
    return VerticalCRSInfo(
        record_id="data-partition:reference-data--CoordinateSystemReference:1.2.0:654321",
        crs_type="VerticalCRS",
        vertical_units="data-partition:reference-data--UnitOfMeasure:m:",
    )


def get_unsupported_vertical_crs_type() -> VerticalCRSInfo:
    return VerticalCRSInfo(
        record_id="data-partition:reference-data--CoordinateSystemReference:1.2.0:654321",
        crs_type="BoundCRS",
        vertical_units="data-partition:reference-data--UnitOfMeasure:m:",
    )


def get_unsupported_vertical_crs_units() -> VerticalCRSInfo:
    return VerticalCRSInfo(
        record_id="data-partition:reference-data--CoordinateSystemReference:1.2.0:654321",
        crs_type="VerticalCrs",
        vertical_units="bar",
    )


def get_random_string(length: int = 20) -> str:
    return "".join(random.choices(string.ascii_lowercase, k=length))


def get_random_grid_geometry() -> GridGeometry:
    return GridGeometry(
        ncol=random.randint(1, 100),
        nrow=random.randint(1, 100),
        xori=random.uniform(0.0, 1000.0),
        yori=random.uniform(0.0, 1000.0),
        xinc=random.uniform(0.0, 1000.0),
        yinc=random.uniform(0.0, 1000.0),
        rotation=random.uniform(0.0, 2 * math.pi),
        left_handed=random.choice([True, False]),
    )


def get_random_valid_z_domain() -> str:
    return random.choice(["TIME", "DEPTH"])


def get_random_valid_source_z_domain() -> str:
    return random.choice(["TVD", "MD", "TVT", "TST", "TIME", "TVDSS", "SSTVD"])


def get_random_valid_z_unit() -> str:
    return random.choice(["meter", "meters", "ms"])


def get_random_invalid_unit_domain_combination() -> Sequence[str]:
    return random.choice([("meter", "TIME"), ("ms", "DEPTH"), ("ms", "DEPTH")])


def get_random_valid_unit_domain_combination() -> Sequence[str]:
    return random.choice([("ms", "TIME"), ("meter", "DEPTH"), ("meters", "DEPTH")])


class TestSurfaceGridRecordToResqml:
    def test_example_data_mapping(self, surface_grid_record) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        resqml_objs = surface_grid_record_to_resqml(
            surface_grid_record,
            uuid_namespace=uuid.uuid4(),
            horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
            vertical_crs_osdu_map=lambda s: vertical_crs_info,
        )
        crs = resqml_objs.crs
        assert surface_grid_record.source.create_user == crs.citation.originator
        assert surface_grid_record.source.update_user == crs.citation.editor
        assert crs.projected_crs.epsg_code == horizontal_crs_info.source_crs_code
        # The test data is a height map (the z-values are all negative) in meters.
        assert crs.vertical_crs.epsg_code == 5714
        equinor_crs_alias = next(
            filter(lambda a: a.authority == "Equinor", crs.aliases)
        )
        osdu_crs_alias = next(
            filter(lambda a: a.identifier == horizontal_crs_info.record_id, crs.aliases)
        )
        assert osdu_crs_alias.authority == "osdu"
        osdu_vertical_crs_alias = next(
            filter(lambda a: a.identifier == vertical_crs_info.record_id, crs.aliases)
        )
        assert osdu_vertical_crs_alias.authority == "osdu"
        assert surface_grid_record.source.crs == equinor_crs_alias.identifier
        assert (
            surface_grid_record.source.z_domain == "TVDSS"
            and not crs.zincreasing_downward
        )

        gri = resqml_objs.gri

        # Rebuild the surface grid record from the metadata.
        ret_surface_grid_record = unflatten_record(
            SurfaceGridRecord,
            {
                m.name: m.value if m.value != "None" else None
                for m in gri.extra_metadata
            },
        )
        assert surface_grid_record == ret_surface_grid_record

        assert surface_grid_record.geometry.ncol == gri.grid2d_patch.slowest_axis_count
        assert surface_grid_record.geometry.nrow == gri.grid2d_patch.fastest_axis_count

        offset1 = gri.grid2d_patch.geometry.points.supporting_geometry.offset[0]
        offset2 = gri.grid2d_patch.geometry.points.supporting_geometry.offset[1]
        origin = gri.grid2d_patch.geometry.points.supporting_geometry.origin

        uv1 = offset1.offset
        spacing1 = offset1.spacing

        uv2 = offset2.offset
        spacing2 = offset2.spacing

        angle_x = np.rad2deg(np.atan2(uv1.coordinate2, uv1.coordinate1))
        angle_y = np.rad2deg(np.atan2(uv2.coordinate2, uv2.coordinate1))

        assert abs(angle_x - surface_grid_record.geometry.rotation) < 1e-12
        assert (
            abs(
                angle_y + (-90)
                if surface_grid_record.geometry.left_handed
                else 90 - surface_grid_record.geometry.rotation
            )
            < 1e-12
        )
        assert abs(surface_grid_record.geometry.xori - origin.coordinate1) < 1e-12
        assert abs(surface_grid_record.geometry.yori - origin.coordinate2) < 1e-12

        assert abs(spacing1.value - surface_grid_record.geometry.xinc) < 1e-12
        assert abs(spacing2.value - surface_grid_record.geometry.yinc) < 1e-12

        assert spacing1.count == surface_grid_record.geometry.ncol - 1
        assert spacing2.count == surface_grid_record.geometry.nrow - 1

    def test_empty_surface_grid_record(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(id="test-id"),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        # The `MISSING_GEOMETRY`-code is the first error that is raised.
        assert exception_info.value.code == SurfaceGridErrorCode.MISSING_GEOMETRY

    def test_partial_geometry(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=GridGeometry(ncol=1),
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert exception_info.value.code == SurfaceGridErrorCode.MISSING_GEOMETRY_FIELDS

    def test_missing_source(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert exception_info.value.code == SurfaceGridErrorCode.MISSING_SOURCE

    def test_missing_source_create_user(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(),
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert (
            exception_info.value.code == SurfaceGridErrorCode.MISSING_SOURCE_CREATE_USER
        )

    def test_missing_source_create_date_utc(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                    ),
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert (
            exception_info.value.code
            == SurfaceGridErrorCode.MISSING_SOURCE_CREATE_DATE_UTC
        )

    def test_missing_source_crs(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert exception_info.value.code == SurfaceGridErrorCode.MISSING_SOURCE_CRS

    def test_missing_source_z_unit(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                    ),
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert exception_info.value.code == SurfaceGridErrorCode.MISSING_SOURCE_Z_UNIT

    def test_missing_source_z_domain(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit=get_random_string(),
                    ),
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert exception_info.value.code == SurfaceGridErrorCode.MISSING_SOURCE_Z_DOMAIN

    def test_invalid_update_user_update_date(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit=get_random_string(),
                        z_domain=get_random_string(),
                        update_user=get_random_string(),
                    ),
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert (
            exception_info.value.code
            == SurfaceGridErrorCode.INVALID_SOURCE_UPDATE_USER_UPDATE_DATE_UTC_COMBINATION
        )

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit=get_random_string(),
                        z_domain=get_random_string(),
                        update_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert (
            exception_info.value.code
            == SurfaceGridErrorCode.INVALID_SOURCE_UPDATE_USER_UPDATE_DATE_UTC_COMBINATION
        )

    def test_missing_z_domain(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit=get_random_string(),
                        z_domain=get_random_string(),
                        update_user=get_random_string(),
                        update_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert exception_info.value.code == SurfaceGridErrorCode.MISSING_Z_DOMAIN

    def test_unsupported_z_domain(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit=get_random_string(),
                        z_domain=get_random_string(),
                        update_user=get_random_string(),
                        update_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                    z_domain=get_random_string(),
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert exception_info.value.code == SurfaceGridErrorCode.UNSUPPORTED_Z_DOMAIN

    def test_unsupported_unit_mapping(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit=get_random_string(),
                        z_domain=get_random_string(),
                        update_user=get_random_string(),
                        update_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                    z_domain=get_random_valid_z_domain(),
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert (
            exception_info.value.code == SurfaceGridErrorCode.UNSUPPORTED_UNIT_MAPPING
        )

    def test_unsupported_unit_domain_combination(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        z_unit, z_domain = get_random_invalid_unit_domain_combination()
        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit=z_unit,
                        z_domain=get_random_string(),
                        update_user=get_random_string(),
                        update_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                    z_domain=z_domain,
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert (
            exception_info.value.code
            == SurfaceGridErrorCode.UNSUPPORTED_UNIT_DOMAIN_COMBINATION
        )

    def test_unsupported_horizontal_crs_type(self) -> None:
        horizontal_crs_info = get_invalid_horizontal_crs_type()
        vertical_crs_info = get_test_vertical_crs_info()

        z_unit, z_domain = get_random_valid_unit_domain_combination()
        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit=z_unit,
                        z_domain=get_random_valid_source_z_domain(),
                        update_user=get_random_string(),
                        update_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                    z_domain=z_domain,
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert (
            exception_info.value.code
            == SurfaceGridErrorCode.UNSUPPORTED_HORIZONTAL_CRS_TYPE
        )

    def test_missing_horizontal_crs_units(self) -> None:
        horizontal_crs_info = get_missing_horizontal_crs_units()
        vertical_crs_info = get_test_vertical_crs_info()

        z_unit, z_domain = get_random_valid_unit_domain_combination()
        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit=z_unit,
                        z_domain=get_random_valid_source_z_domain(),
                        update_user=get_random_string(),
                        update_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                    z_domain=z_domain,
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert (
            exception_info.value.code
            == SurfaceGridErrorCode.MISSING_HORIZONTAL_CRS_UNITS
        )

    def test_invalid_epsg_code(self) -> None:
        horizontal_crs_info = get_invalid_horizontal_epsg_code()
        vertical_crs_info = get_test_vertical_crs_info()

        z_unit, z_domain = get_random_valid_unit_domain_combination()
        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit=z_unit,
                        z_domain=get_random_valid_source_z_domain(),
                        update_user=get_random_string(),
                        update_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                    z_domain=z_domain,
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert exception_info.value.code == SurfaceGridErrorCode.INVALID_EPSG_CODE

        horizontal_crs_info = get_invalid_horizontal_epsg_code_projected_crs()
        vertical_crs_info = get_test_vertical_crs_info()

        z_unit, z_domain = get_random_valid_unit_domain_combination()
        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit=z_unit,
                        z_domain=get_random_valid_source_z_domain(),
                        update_user=get_random_string(),
                        update_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                    z_domain=z_domain,
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert exception_info.value.code == SurfaceGridErrorCode.INVALID_EPSG_CODE

    def test_unsupported_horizontal_crs_units(self) -> None:
        horizontal_crs_info = get_invalid_horizontal_crs_units()
        vertical_crs_info = get_test_vertical_crs_info()

        z_unit, z_domain = get_random_valid_unit_domain_combination()
        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit=z_unit,
                        z_domain=get_random_valid_source_z_domain(),
                        update_user=get_random_string(),
                        update_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                    z_domain=z_domain,
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert (
            exception_info.value.code
            == SurfaceGridErrorCode.UNSUPPORTED_HORIZONTAL_CRS_UNITS
        )

    def test_unsupported_source_z_domain(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        z_unit, z_domain = get_random_valid_unit_domain_combination()
        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit=z_unit,
                        z_domain=get_random_string(),
                        update_user=get_random_string(),
                        update_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                    z_domain=z_domain,
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert (
            exception_info.value.code
            == SurfaceGridErrorCode.UNSUPPORTED_SOURCE_Z_DOMAIN
        )

    def test_unsupported_vertical_epsg_code(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_test_vertical_crs_info()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit="ft",
                        z_domain=get_random_valid_source_z_domain(),
                        update_user=get_random_string(),
                        update_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                    z_domain="DEPTH",
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert (
            exception_info.value.code
            == SurfaceGridErrorCode.UNSUPPORTED_VERTICAL_EPSG_CODE
        )

    def test_unsupported_vertical_crs_type(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_unsupported_vertical_crs_type()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit="m",
                        z_domain=get_random_valid_source_z_domain(),
                        update_user=get_random_string(),
                        update_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                    z_domain="DEPTH",
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert (
            exception_info.value.code
            == SurfaceGridErrorCode.UNSUPPORTED_VERTICAL_CRS_TYPE
        )

    def test_unsupported_vertical_crs_units(self) -> None:
        horizontal_crs_info = get_test_horizontal_crs_info()
        vertical_crs_info = get_unsupported_vertical_crs_units()

        with pytest.raises(SurfaceGridProcessingError) as exception_info:
            surface_grid_record_to_resqml(
                SurfaceGridRecord(
                    id=get_random_string(),
                    geometry=get_random_grid_geometry(),
                    source=InterpretationSourceMetadata(
                        create_user=get_random_string(),
                        create_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                        crs=get_random_string(),
                        z_unit="m",
                        z_domain=get_random_valid_source_z_domain(),
                        update_user=get_random_string(),
                        update_date_utc=datetime.datetime.now(tz=datetime.timezone.utc),
                    ),
                    z_domain="DEPTH",
                ),
                uuid_namespace=uuid.uuid4(),
                horizontal_crs_osdu_map=lambda s: horizontal_crs_info,
                vertical_crs_osdu_map=lambda s: vertical_crs_info,
            )

        assert (
            exception_info.value.code
            == SurfaceGridErrorCode.UNSUPPORTED_VERTICAL_CRS_UNITS
        )
