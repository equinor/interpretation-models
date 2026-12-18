import enum
import math
from dataclasses import dataclass
import typing
import uuid

import numpy as np
import resqml_objects.v201 as ro
from resqml_objects.surface_helpers import rotate_2d_vector
from interpretation_models.models import SurfaceGridRecord
from interpretation_models.tables import flatten_record


@dataclass(frozen=True)
class HorizontalCRSInfo:
    record_id: str
    code_space: str
    code_as_number: int
    crs_type: str
    horizontal_units: str | None
    source_crs_authority: str | None
    source_crs_code: int | None


@dataclass(frozen=True)
class VerticalCRSInfo:
    record_id: str
    crs_type: str
    vertical_units: str | None


class SurfaceGridErrorCode(enum.StrEnum):
    MISSING_Z_DOMAIN = "Missing z-domain"
    MISSING_SOURCE = "Missing source"
    MISSING_SOURCE_CRS = "Missing source CRS"
    MISSING_SOURCE_Z_UNIT = "Missing source z-unit"
    MISSING_SOURCE_Z_DOMAIN = "Missing source z-domain"
    MISSING_SOURCE_CREATE_USER = "Missing source create user"
    MISSING_SOURCE_CREATE_DATE_UTC = "Missing source create date"
    MISSING_GEOMETRY = "Missing geometry"
    MISSING_GEOMETRY_FIELDS = "Missing geometry fields"
    MISSING_HORIZONTAL_CRS_UNITS = "Missing horizontal CRS units"
    MISSING_VERTICAL_CRS_UNITS = "Missing vertical CRS units"
    UNSUPPORTED_Z_DOMAIN = "Unsupported z-domain"
    UNSUPPORTED_SOURCE_Z_DOMAIN = "Unsupported source z-domain"
    UNSUPPORTED_UNIT_MAPPING = "Unsupported unit mapping"
    UNSUPPORTED_VERTICAL_CRS_TYPE = "Unsupported vertical CRS type"
    UNSUPPORTED_VERTICAL_EPSG_CODE = "Unsupported vertical EPSG code"
    UNSUPPORTED_VERTICAL_CRS_UNITS = "Unsupported vertical crs units"
    UNSUPPORTED_UNIT_DOMAIN_COMBINATION = (
        "Unsupported combination of z-units and z-domain"
    )
    UNSUPPORTED_HORIZONTAL_CRS_TYPE = "Unsupported horizontal CRS type"
    UNSUPPORTED_HORIZONTAL_CRS_UNITS = "Unsupported horizontal CRS units"
    INVALID_EPSG_CODE = "Invalid EPSG-code"
    INVALID_SOURCE_CRS_AUTHORITY = "Invalid source CRS authority"
    INVALID_SOURCE_UPDATE_USER_UPDATE_DATE_UTC_COMBINATION = (
        "Invalid combination of source update user or update date"
    )
    INVALID_VERTICAL_UOM_AND_VERTICAL_CRS_UNITS_COMBINATION = (
        "Invalid combination of vertical uom and units from the vertical CRS"
    )


class SurfaceGridProcessingError(Exception):
    def __init__(
        self,
        code: SurfaceGridErrorCode,
        surface: SurfaceGridRecord,
        message: str | None = None,
    ) -> None:
        super().__init__(message if message is not None else str(code))
        self.code = code
        self.surface = surface


def _time_length_unit_mapper(unit: str) -> ro.TimeUom | ro.LengthUom:
    # Clean the units; make them lower and strip trailing whitespace.
    unit = unit.lower().strip()

    try:
        return ro.LengthUom(unit)
    except ValueError:
        pass

    try:
        return ro.TimeUom(unit)
    except ValueError:
        pass

    match unit:
        case "meter" | "meters":
            return ro.LengthUom.M

    raise NotImplementedError(
        f"Unit {unit} currently does not have a mapping to RESQML units"
    )


def _zincreasing_downward_map(z_domain: str) -> bool:
    # Clean the domain text.
    z_domain = z_domain.upper().strip()

    if z_domain in ["TVD", "MD", "TVT", "TST", "TIME"]:
        return True
    elif z_domain in ["TVDSS", "SSTVD"]:
        return False

    raise NotImplementedError(f"Domain {z_domain} is currently not covered")


class VerticalEPSGCode(enum.IntEnum):
    MSL_DEPTH_METER = 5715
    MSL_HEIGHT_METER = 5714


def _get_vertical_epsg_code(
    vertical_uom: ro.LengthUom, zincreasing_downward: bool
) -> VerticalEPSGCode:
    match (vertical_uom, zincreasing_downward):
        case (ro.LengthUom.M, True):
            return VerticalEPSGCode.MSL_DEPTH_METER
        case (ro.LengthUom.M, False):
            return VerticalEPSGCode.MSL_HEIGHT_METER

    raise NotImplementedError(
        "Unsupported combination of vertical_uom and zincreasing_downward: "
        f"({vertical_uom = }, {zincreasing_downward = })"
    )


class SurfaceGridResqmlObject(typing.NamedTuple):
    epc: ro.obj_EpcExternalPartReference
    crs: ro.AbstractLocal3dCrs
    gri: ro.obj_Grid2dRepresentation
    path_in_hdf_file: str


def surface_grid_record_to_resqml(
    surface: SurfaceGridRecord,
    uuid_namespace: uuid.UUID,
    horizontal_crs_osdu_map: typing.Callable[[str], HorizontalCRSInfo],
    vertical_crs_osdu_map: typing.Callable[[str], VerticalCRSInfo],
    description: str | None = None,
) -> SurfaceGridResqmlObject:
    """Function mapping a `SurfaceGridRecord`-object to RESQML v2.0.1 objects.

    Parameters
    ----------
    surface
        A `SurfaceGridRecord`-object to be mapped to RESQML.
    uuid_namespace
        A `uuid.UUID`-object that can be used as a namespace in the
        `uuid.uuid5`-call. The purpose is to ensure reproducible uuid-strings
        within a shared namespace.
    horizontal_crs_osdu_map
        A callback that takes in a crs-string (read from
        `SurfaceGridRecord.source.crs`) and returns a `HorizontalCRSInfo`-object. The
        intention is to the delegate the connection details to the caller.
    vertical_crs_osdu_map
        A callback that takes in an integer EPSG-code (as a string) determine
        from the direction of the z-axis and the units of the z-values for the
        `SurfaceGridRecord`, and returns a `VerticalCRSInfo`-object. The
        intention is to the delegate the connection details to the caller.
    description
        An optional descriptive string that can be included. This string has no
        functional value, but can be useful for logging purposes.

    Returns
    -------
    SurfaceGridResqmlObject
        The three RESQML v2.0.1 objects needed to represent a regular surface
        grid, along with the `path_in_hdf_file`-string used to index the array.
    """
    if surface.geometry is None:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.MISSING_GEOMETRY,
            surface=surface,
        )

    missing_fields = [
        field_name
        for field_name in surface.geometry.__class__.model_fields
        if getattr(surface.geometry, field_name) is None
    ]

    if missing_fields:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.MISSING_GEOMETRY_FIELDS,
            surface=surface,
            message=f"Missing fields: {', '.join(missing_fields)}",
        )

    # Explicit asserts to ensure mypy understands that the fields are set.
    assert surface.geometry.rotation is not None
    assert surface.geometry.ncol is not None
    assert surface.geometry.nrow is not None

    if surface.source is None:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.MISSING_SOURCE,
            surface=surface,
        )

    if surface.source.create_user is None:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.MISSING_SOURCE_CREATE_USER,
            surface=surface,
        )

    if surface.source.create_date_utc is None:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.MISSING_SOURCE_CREATE_DATE_UTC,
            surface=surface,
        )

    if surface.source.crs is None:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.MISSING_SOURCE_CRS,
            surface=surface,
        )

    if surface.source.z_unit is None:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.MISSING_SOURCE_Z_UNIT,
            surface=surface,
        )

    if surface.source.z_domain is None:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.MISSING_SOURCE_Z_DOMAIN,
            surface=surface,
        )

    # Check that `surface.source.update_user` and
    # `surface.source.update_date_utc` are both set or unset at the same time.
    # If only one of them are set, this is treated as invalid data.
    if (
        surface.source.update_user is None
        and surface.source.update_date_utc is not None
    ):
        raise SurfaceGridProcessingError(
            code=(
                SurfaceGridErrorCode.INVALID_SOURCE_UPDATE_USER_UPDATE_DATE_UTC_COMBINATION
            ),
            surface=surface,
            message="Source update date is set, but missing source update user",
        )
    elif (
        surface.source.update_user is not None
        and surface.source.update_date_utc is None
    ):
        raise SurfaceGridProcessingError(
            code=(
                SurfaceGridErrorCode.INVALID_SOURCE_UPDATE_USER_UPDATE_DATE_UTC_COMBINATION
            ),
            surface=surface,
            message="Source update user is set, but missing source update date",
        )

    if surface.z_domain is None:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.MISSING_Z_DOMAIN,
            surface=surface,
        )

    # We currently don't process any other domains than `"TIME"` and `"DEPTH"`.
    if surface.z_domain.lower() not in ["time", "depth"]:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.UNSUPPORTED_Z_DOMAIN,
            surface=surface,
            message=(
                f"Domain '{surface.z_domain}' is invalid. Only 'TIME' and 'DEPTH' are "
                "supported"
            ),
        )

    # Use repeatable uuuids.
    epc_uuid = str(uuid.uuid5(uuid_namespace, f"{surface.id}|epc"))
    crs_uuid = str(uuid.uuid5(uuid_namespace, f"{surface.id}|crs"))
    gri_uuid = str(uuid.uuid5(uuid_namespace, f"{surface.id}|grid"))

    title = surface.source.name or surface.id

    shared_citation = ro.Citation(
        # Use the same title for all three objects. The type of the object will
        # distinguish them.
        title=title,
        # We use the source creator and editor for the originator and editor
        # fields. Same for creation and update datetimes.
        originator=surface.source.create_user,
        # The `editor`-field can be `None`.
        editor=surface.source.update_user,
        creation=surface.source.create_date_utc,
        # The `last_update`-field can be `None`.
        last_update=surface.source.update_date_utc,
        description=description,
    )

    # No additional metadata on the epc-object. It is often ignored later on.
    epc = ro.obj_EpcExternalPartReference(citation=shared_citation, uuid=epc_uuid)

    # Put the raw CRS-string into an `ObjectAlias`-object.
    raw_crs_alias = ro.ObjectAlias(
        identifier=surface.source.crs,
        description="Id of the horizontal crs in Equinor",
        # Equinor is the authority for the `ST_`-strings.
        authority="Equinor",
    )
    # Create a list of aliases.
    aliases = [raw_crs_alias]

    try:
        z_unit = _time_length_unit_mapper(surface.source.z_unit)
    except NotImplementedError as e:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.UNSUPPORTED_UNIT_MAPPING,
            surface=surface,
        ) from e

    # Check that the z-unit makes sense for the z-domain. A length-based
    # (`ro.LengthUom`) z-unit should have a z-domain of `"DEPTH"`. Similarly,
    # for the time-based units and domain. Otherwise the combination is
    # invalid.
    if not (
        isinstance(z_unit, ro.LengthUom)
        and surface.z_domain == "DEPTH"
        or isinstance(z_unit, ro.TimeUom)
        and surface.z_domain == "TIME"
    ):
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.UNSUPPORTED_UNIT_DOMAIN_COMBINATION,
            surface=surface,
            message=(
                f"Invalid combination of z-unit ({z_unit} from "
                f"{surface.source.z_unit}) and z-domain ({surface.z_domain})"
            ),
        )

    # We will look up the crs-string via OSDU core. From this we get (1) the
    # projected EPSG-code (if there is an EPSG-code), (2) the projected unit,
    # and (3) an id to the reference crs in OSDU core.
    # The `SurfaceGridRecord`-object currently only supports a single
    # crs-string, and this _must_ be a projected (horizontal) crs (otherwise we
    # don't support it).  In other words, we should not get any vertical
    # crs-strings.
    horizontal_osdu_crs = horizontal_crs_osdu_map(surface.source.crs)

    # Catch invalid crs types. We only deal with projected and bound crses.
    if horizontal_osdu_crs.crs_type.lower() not in ["projectedcrs", "boundcrs"]:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.UNSUPPORTED_HORIZONTAL_CRS_TYPE,
            surface=surface,
        )

    # If the horizontal units are missing (i.e., `None`), we are most likely
    # dealing with a vertical crs, which we do not support. This should be
    # caught in the previous check for the `crs_type`.
    if horizontal_osdu_crs.horizontal_units is None:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.MISSING_HORIZONTAL_CRS_UNITS,
            surface=surface,
            message=(
                f"Missing horizontal units for crs '{surface.source.crs}' from OSDU"
            ),
        )

    projected_crs: ro.ProjectedCrsEpsgCode | ro.ProjectedUnknownCrs
    if horizontal_osdu_crs.code_space.lower() == "epsg":
        projected_epsg_code = horizontal_osdu_crs.code_as_number

        if projected_epsg_code >= 32767 or projected_epsg_code < 1024:
            raise SurfaceGridProcessingError(
                code=SurfaceGridErrorCode.INVALID_EPSG_CODE,
                surface=surface,
                message=(f"Invalid EPSG-code ({projected_epsg_code}) from OSDU"),
            )

        projected_crs = ro.ProjectedCrsEpsgCode(epsg_code=projected_epsg_code)
    elif horizontal_osdu_crs.code_space.lower() == "equinor":
        # Check if the bound CRS uses an EPSG-code for its source crs. If so,
        # we populate the projected crs with this code.
        if (
            horizontal_osdu_crs.source_crs_authority is not None
            and horizontal_osdu_crs.source_crs_code is not None
        ):
            if horizontal_osdu_crs.source_crs_authority.lower() != "epsg":
                raise SurfaceGridProcessingError(
                    code=SurfaceGridErrorCode.INVALID_SOURCE_CRS_AUTHORITY,
                    surface=surface,
                    message=(
                        "Invalid source CRS authority "
                        f"({horizontal_osdu_crs.source_crs_authority}) from OSDU"
                    ),
                )

            projected_epsg_code = horizontal_osdu_crs.source_crs_code

            if projected_epsg_code >= 32767 or projected_epsg_code < 1024:
                raise SurfaceGridProcessingError(
                    code=SurfaceGridErrorCode.INVALID_EPSG_CODE,
                    surface=surface,
                    message=(f"Invalid EPSG-code ({projected_epsg_code}) from OSDU"),
                )
            projected_crs = ro.ProjectedCrsEpsgCode(
                epsg_code=horizontal_osdu_crs.source_crs_code
            )
        else:
            # Add the EPSG-like code from Equinor as an unknown crs.
            projected_crs = ro.ProjectedUnknownCrs(
                unknown=f"Equinor code: {horizontal_osdu_crs.code_as_number}",
            )

    # Hacky way to get the data partition id for comparing the projected uom
    # values.
    data_partition_id = horizontal_osdu_crs.record_id.split(":")[0]
    projected_uom_map = {
        f"{data_partition_id}:reference-data--UnitOfMeasure:m:": ro.LengthUom.M,
    }

    try:
        projected_uom = projected_uom_map[horizontal_osdu_crs.horizontal_units]
    except KeyError:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.UNSUPPORTED_HORIZONTAL_CRS_UNITS,
            surface=surface,
            message=(
                "Unsupported OSDU horizontal units: "
                f"{horizontal_osdu_crs.horizontal_units}"
            ),
        )

    if isinstance(z_unit, ro.LengthUom):
        vertical_uom = z_unit
    else:
        # Here the data is in the time-domain, and we have a time-unit
        # (e.g., milliseconds) for the z-axis. However, this should be put
        # in the `time_uom`-field of the `ro.obj_LocalTime3dCrs`-object.
        # The `vertical_uom`-field should ideally be connected to a vertical
        # crs, but as this is missing we assume meters. The
        # `vertical_uom`-field is a little strange in this case.
        vertical_uom = ro.LengthUom.M

    try:
        # The direction of positive z-values is decided by the
        # `source.z_domain`.
        zincreasing_downward = _zincreasing_downward_map(surface.source.z_domain)
    except NotImplementedError as e:
        raise SurfaceGridProcessingError(
            code=SurfaceGridErrorCode.UNSUPPORTED_SOURCE_Z_DOMAIN,
            surface=surface,
        ) from e

    if isinstance(z_unit, ro.LengthUom):
        # Get vertical EPSG-code based on vertical units and the direction of the
        # vertical axis.
        try:
            vertical_epsg_code = _get_vertical_epsg_code(
                vertical_uom, zincreasing_downward
            )
        except NotImplementedError as e:
            raise SurfaceGridProcessingError(
                code=SurfaceGridErrorCode.UNSUPPORTED_VERTICAL_EPSG_CODE,
                surface=surface,
            ) from e

        vertical_crs: ro.VerticalCrsEpsgCode | ro.VerticalUnknownCrs = (
            ro.VerticalCrsEpsgCode(epsg_code=int(vertical_epsg_code))
        )
        osdu_vertical_crs = vertical_crs_osdu_map(str(vertical_epsg_code))

        if osdu_vertical_crs.crs_type.lower() != "verticalcrs":
            raise SurfaceGridProcessingError(
                code=SurfaceGridErrorCode.UNSUPPORTED_VERTICAL_CRS_TYPE,
                surface=surface,
                message=(
                    "Unsupported vertical coordinate system type: "
                    f"{osdu_vertical_crs.crs_type}"
                ),
            )

        vertical_uom_map = {
            f"{data_partition_id}:reference-data--UnitOfMeasure:m:": ro.LengthUom.M,
        }
        if osdu_vertical_crs.vertical_units is None:
            raise SurfaceGridProcessingError(
                code=SurfaceGridErrorCode.MISSING_VERTICAL_CRS_UNITS,
                surface=surface,
                message="Missing vertical CRS units from OSDU",
            )

        try:
            osdu_vertical_uom = vertical_uom_map[osdu_vertical_crs.vertical_units]
        except KeyError:
            raise SurfaceGridProcessingError(
                code=SurfaceGridErrorCode.UNSUPPORTED_VERTICAL_CRS_UNITS,
                surface=surface,
                message=(
                    "Unsupported OSDU vertical units: "
                    f"{osdu_vertical_crs.vertical_units}"
                ),
            )

        # NOTE: This error can not be raised in the current form of the code.
        # For this test to fail we need at least two elements in the
        # `vertical_uom_map` or more options for the `_get_vertical_epsg_code`.
        # Or that we are inconsistent in `_get_vertical_epsg_code`.
        if osdu_vertical_uom != vertical_uom:
            raise SurfaceGridProcessingError(
                code=SurfaceGridErrorCode.INVALID_VERTICAL_UOM_AND_VERTICAL_CRS_UNITS_COMBINATION,
                surface=surface,
                message=(
                    "The vertical units from OSDU does not match the vertical units "
                    "from the surface grid record: "
                    f"{osdu_vertical_crs.vertical_units} != {vertical_uom}"
                ),
            )

        osdu_vertical_crs_alias = ro.ObjectAlias(
            identifier=osdu_vertical_crs.record_id,
            description="Id of the vertical crs in OSDU core",
            authority="osdu",
        )
        aliases.append(osdu_vertical_crs_alias)
    else:
        vertical_crs = ro.VerticalUnknownCrs(unknown="not applicable")

    osdu_crs_alias = ro.ObjectAlias(
        identifier=horizontal_osdu_crs.record_id,
        description="Id of horizontal crs in OSDU core",
        authority="osdu",
    )
    aliases.append(osdu_crs_alias)

    crs: ro.obj_LocalDepth3dCrs | ro.obj_LocalTime3dCrs
    if isinstance(z_unit, ro.LengthUom):
        crs = ro.obj_LocalDepth3dCrs(
            citation=shared_citation,
            uuid=crs_uuid,
            vertical_crs=vertical_crs,
            projected_crs=projected_crs,
            # Explictily set zero rotation for the crs. The rotation is kept in the
            # grid instead.
            areal_rotation=ro.PlaneAngleMeasure(value=0.0, uom=ro.PlaneAngleUom.RAD),
            # Zero offset for the crs. Leave the local crs unaltered from the
            # global crs (the EPSG-code, or crs-references in the aliases).
            xoffset=0.0,
            yoffset=0.0,
            zoffset=0.0,
            # We leave the axis-order to be the "canonical" choice.
            projected_axis_order=ro.AxisOrder2d.EASTING_NORTHING,
            projected_uom=projected_uom,
            # See comments above on the strangeness of this field when we are
            # dealing with a `ro.obj_LocalTime3dCrs`-object.
            vertical_uom=vertical_uom,
            zincreasing_downward=zincreasing_downward,
            aliases=aliases,
        )
    else:
        assert isinstance(z_unit, ro.TimeUom)
        crs = ro.obj_LocalTime3dCrs(
            time_uom=z_unit,
            citation=shared_citation,
            uuid=crs_uuid,
            vertical_crs=vertical_crs,
            projected_crs=projected_crs,
            # Explictily set zero rotation for the crs. The rotation is kept in the
            # grid instead.
            areal_rotation=ro.PlaneAngleMeasure(value=0.0, uom=ro.PlaneAngleUom.RAD),
            # Zero offset for the crs. Leave the local crs unaltered from the
            # global crs (the EPSG-code, or crs-references in the aliases).
            xoffset=0.0,
            yoffset=0.0,
            zoffset=0.0,
            # We leave the axis-order to be the "canonical" choice.
            projected_axis_order=ro.AxisOrder2d.EASTING_NORTHING,
            projected_uom=projected_uom,
            # See comments above on the strangeness of this field when we are
            # dealing with a `ro.obj_LocalTime3dCrs`-object.
            vertical_uom=vertical_uom,
            zincreasing_downward=zincreasing_downward,
            aliases=aliases,
        )

    # The `geometry.left_handed`-field is the same as the `yflip`-parameter in
    # `xtgeo`, and should be interpreted as such (i.e., it is independent of
    # the direction of z). If `geometry.left_handed == True` we have that:
    #
    #   y[0] = y_0, y[1] = y_0 + dy, ..., y[n - 1] = y_0 + (n - 1) * dy,
    #
    # and for `geometry.left_handed == False` we get the opposite:
    #
    #   y[0] = y_0, y[1] = y_0 - dy, ..., y[n - 1] = y_0 - (n - 1) * dy,
    #
    # where we assume that `yinc` (called `dy` in this comment) is positive.
    # Handling this flag can be done two ways (not at the same time!!!):
    #
    #   1. Flip the sign of the y-unit vector.
    #   2. Flip the sign of `yinc`.
    #
    # Of these we will choose 1, as a negative value for the step-size seems
    # unorthodox.

    # Convert the rotation in degrees to radians.
    angle = math.radians(surface.geometry.rotation)

    # With `surface.geometry.left_handed == True` we have the first axis
    # rotated by an angle `angle` from "x-axis" ([1.0, 0.0]-direction), and the
    # second axis rotated an additional 90 degrees from the first axis (or
    # rotating by the same angle `angle` relative to "y-axis" (the [0.0,
    # 1.0]-direction)).
    #
    #   y
    #   ^
    #   |           with z pointing into the screen.
    #   |
    #   ----> x
    #
    # _If_ the z-axis points down (which it often does in our
    # case) this would constitute a left-handed three dimensional system (note
    # that the flag `surface.geometry.left_handed` is independent of the z-axis
    # set from the domain and should be seen as the handedness of a system with
    # a fixed z-axis pointing down). When `surface.geometry.left_handed ==
    # False` the second axis (the "y-axis") is mirrored over the first axis.
    # This corresponds to rotating the second axis by an angle `angle + pi`
    # relative to the "y-axis" ([0.0, 1.0]-direction).
    #
    #   ----> x
    #   |
    #   |           with z pointing into the screen.
    #   v
    #   y
    #
    unit_vec_1 = np.squeeze(rotate_2d_vector(np.array([1.0, 0.0]), angle=angle))
    unit_vec_2 = np.squeeze(rotate_2d_vector(np.array([0.0, 1.0]), angle=angle))

    if not surface.geometry.left_handed:
        # Right-handed system (when z is pointing down) so we rotate the second
        # axis by an angle `pi`, i.e., flip the sign of the unit vector.
        unit_vec_2 = -unit_vec_2

    gri = ro.obj_Grid2dRepresentation.from_regular_surface(
        citation=shared_citation,
        uuid=gri_uuid,
        crs=crs,
        epc_external_part_reference=epc,
        shape=(surface.geometry.ncol, surface.geometry.nrow),
        origin=np.array([surface.geometry.xori, surface.geometry.yori]),
        spacing=np.array([surface.geometry.xinc, surface.geometry.yinc]),
        unit_vec_1=unit_vec_1,
        unit_vec_2=unit_vec_2,
        extra_metadata=[
            ro.NameValuePair(name=k, value=str(v))
            for k, v in flatten_record(surface).items()
        ],
    )

    assert isinstance(gri.grid2d_patch.geometry.points, ro.Point3dZValueArray)
    assert isinstance(gri.grid2d_patch.geometry.points.zvalues, ro.DoubleHdf5Array)

    return SurfaceGridResqmlObject(
        epc=epc,
        crs=crs,
        gri=gri,
        path_in_hdf_file=gri.grid2d_patch.geometry.points.zvalues.values.path_in_hdf_file,
    )
