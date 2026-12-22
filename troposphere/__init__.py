# Copyright (c) 2012-2025, Mark Peek <mark@peek.org>
# All rights reserved.
#
# See LICENSE file for full license.
from __future__ import annotations

import collections.abc
import json
import re
import sys
import types
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Dict,
    List,
    NoReturn,
    Optional,
    Set,
    Tuple,
    Type,
    TypeVar,
    Union,
    cast,
    overload,
)

import cfn_flip  # type: ignore

from . import validators

if TYPE_CHECKING:
    from .type_defs.protocols import JSONreprProtocol, ToDictProtocol

    # We cannot `from .type_defs.compat import Final` here for now
    # https://github.com/microsoft/pyright/issues/4197
    if sys.version_info < (3, 8):
        from typing_extensions import Final
    else:
        from typing import Final

__version__ = "4.11.1"

# constants for DeletionPolicy and UpdateReplacePolicy
Delete: Final[str] = "Delete"
Retain: Final[str] = "Retain"
RetainExceptOnCreate: Final[str] = "RetainExceptOnCreate"
Snapshot: Final[str] = "Snapshot"

# Pseudo Parameters
AWS_ACCOUNT_ID: Final[str] = "AWS::AccountId"
AWS_NOTIFICATION_ARNS: Final[str] = "AWS::NotificationARNs"
AWS_NO_VALUE: Final[str] = "AWS::NoValue"
AWS_PARTITION: Final[str] = "AWS::Partition"
AWS_REGION: Final[str] = "AWS::Region"
AWS_STACK_ID: Final[str] = "AWS::StackId"
AWS_STACK_NAME: Final[str] = "AWS::StackName"
AWS_URL_SUFFIX: Final[str] = "AWS::URLSuffix"

# Template Limits
MAX_MAPPINGS: Final[int] = 200
MAX_OUTPUTS: Final[int] = 200
MAX_PARAMETERS: Final[int] = 200
MAX_RESOURCES: Final[int] = 500
PARAMETER_TITLE_MAX: Final[int] = 255


valid_names = re.compile(r"^[a-zA-Z0-9]+$")
# Inside an Fn::ForEach loop, titles also use ${Identifier} or &{Identifier}
valid_loop_names = re.compile(r"^(?:[a-zA-Z0-9]|[$&]\{[a-zA-Z0-9]+\})+$")
loop_placeholder = re.compile(r"[$&]\{([a-zA-Z0-9]+)\}")
FOREACH_PREFIX: Final[str] = "Fn::ForEach::"


def is_aws_object_subclass(cls: Any) -> bool:
    is_aws_object = False
    try:
        is_aws_object = issubclass(cls, BaseAWSObject)
    # prop_type isn't a class
    except TypeError:
        pass
    return is_aws_object


@overload
def encode_to_dict(
    obj: Union[Dict[str, Any], JSONreprProtocol, ToDictProtocol],
) -> Dict[str, Any]: ...


@overload
def encode_to_dict(obj: Union[List[Any], Tuple[Any]]) -> List[Dict[str, Any]]: ...


@overload
def encode_to_dict(obj: Optional[str]) -> Optional[str]: ...


def encode_to_dict(
    obj: Union[
        Dict[str, Any], List[Any], JSONreprProtocol, ToDictProtocol, Tuple[Any], Any
    ],
) -> Union[Dict[str, Any], List[Any], Any]:
    if hasattr(obj, "to_dict"):
        # Calling encode_to_dict to ensure object is
        # nomalized to a base dictionary all the way down.
        return encode_to_dict(cast("ToDictProtocol", obj).to_dict())

    if isinstance(obj, (list, tuple)):
        obj = cast(Union[list[Any], tuple[Any]], obj)
        new_lst: List[Dict[str, Any]] = []
        for o in obj:
            new_lst.append(encode_to_dict(o))  # type: ignore
        return new_lst

    if isinstance(obj, dict):
        obj = cast(dict, obj)  # type: ignore
        props: Dict[str, Any] = {}
        for name, prop in obj.items():  # type: ignore
            props[name] = encode_to_dict(prop)  # type: ignore
        return props

    # This is useful when dealing with external libs using
    # this format. Specifically awacs.
    if hasattr(obj, "JSONrepr"):
        return encode_to_dict(cast("JSONreprProtocol", obj).JSONrepr())

    return obj


def title_reference(title: Optional[str]) -> Any:
    """
    Returns what refers to an object with the given title. A title with
    ${Identifier} placeholders names a resource repeated by an Fn::ForEach
    loop, and the transform only substitutes those inside intrinsic functions,
    so it is wrapped in Fn::Sub.
    """
    if title is None or not loop_placeholder.search(title):
        return title
    if "&{" in title:
        raise ValueError(
            f'"{title}" can\'t be referenced: &{{}} placeholders are only '
            "substituted in keys, not inside Fn::Sub"
        )
    return Sub(title)


def depends_on_helper(
    obj: Optional[Union[List[object], object]],
) -> Union[Optional[str], List[Optional[str]], List[Any], Any]:
    """Handles using .title if the given object is a troposphere resource.

    If the given object is a troposphere resource, use the `.title` attribute
    of that resource. If it's a string, just use the string. This should allow
    more pythonic use of DependsOn.
    """
    if isinstance(obj, AWSObject):
        if obj.title and loop_placeholder.search(obj.title):
            raise ValueError(
                f'DependsOn "{obj.title}" isn\'t supported: resources repeated by '
                "an Fn::ForEach loop can't be named in DependsOn yet"
            )
        return obj.title
    elif isinstance(obj, list):
        return list(map(depends_on_helper, cast(List[object], obj)))
    return obj


__BaseAWSObjectTypeVar = TypeVar("__BaseAWSObjectTypeVar", bound="BaseAWSObject")


class BaseAWSObject:
    # Objects that an Fn::ForEach loop can repeat may use loop placeholders
    # such as ${Name} in their titles.
    allow_loop_placeholders: bool = False
    attributes: List[str]
    dictname: Optional[str]
    do_validation: bool
    properties: Dict[str, Any]
    propnames: Set[str]
    props: PropsDictType = {}
    resource: Dict[str, Any]
    resource_type: Optional[str]
    template: Optional[Template]
    title: Optional[str]

    def __init__(
        self,
        title: Optional[str],
        template: Optional[Template] = None,
        validation: bool = True,
        **kwargs: Any,
    ) -> None:
        self.title = title
        self.template = template
        self.do_validation = validation
        # Cache the keys for validity checks
        self.propnames = set(self.props.keys())
        self.attributes = [
            "Condition",
            "CreationPolicy",
            "DeletionPolicy",
            "DependsOn",
            "Metadata",
            "UpdatePolicy",
            "UpdateReplacePolicy",
        ]

        # try to validate the title if its there
        if self.title:
            self.validate_title()

        # Create the list of properties set on this object by the user
        self.properties = {}
        dictname = getattr(self, "dictname", None)
        if dictname:
            self.resource = {
                dictname: self.properties,
            }
        else:
            self.resource = self.properties
        if hasattr(self, "resource_type") and self.resource_type is not None:
            self.resource["Type"] = self.resource_type
        self.__initialized = True

        # Check for properties defined in the class
        for k, (_, _required) in self.props.items():
            v = getattr(type(self), k, None)
            if v is not None and k not in kwargs:
                self.__setattr__(k, v)

        # Now that it is initialized, populate it with the kwargs
        for k, v in kwargs.items():
            self.__setattr__(k, v)

        self.add_to_template()

    def add_to_template(self) -> None:
        # Bound it to template if we know it
        if self.template is not None:
            self.template.add_resource(self)

    def __getattr__(self, name: str) -> Any:
        # If pickle loads this object, then __getattr__ will cause
        # an infinite loop when pickle invokes this object to look for
        # __setstate__ before attributes is "loaded" into this object.
        # Therefore, short circuit the rest of this call if attributes
        # is not loaded yet.
        if "attributes" not in self.__dict__:
            raise AttributeError(name)
        try:
            if name in self.attributes:
                return self.resource[name]
            else:
                return self.properties.__getitem__(name)
        except KeyError:
            # Fall back to the name attribute in the object rather than
            # in the properties dict. This is for non-OpenStack backwards
            # compatibility since OpenStack objects use a "name" property.
            if name == "name":
                return self.__getattribute__("title")
            raise AttributeError(name)

    def __setattr__(self, name: str, value: Any) -> None:
        if (
            name in self.__dict__.keys()
            or "_BaseAWSObject__initialized" not in self.__dict__
        ):
            return dict.__setattr__(self, name, value)  # type: ignore
        elif name in self.attributes:
            if name == "DependsOn":
                self.resource[name] = depends_on_helper(value)
            else:
                self.resource[name] = value
            return None
        elif name in self.propnames:
            # Check the type of the object and compare against what we were
            # expecting.
            expected_type = self.props[name][0]

            # If the value is a AWSHelperFn we can't do much validation
            # we'll have to leave that to Amazon. Maybe there's another way
            # to deal with this that we'll come up with eventually
            #
            # Don't do this for Tags since we can validate the assigned type below
            if isinstance(value, AWSHelperFn) and not isinstance(value, Tags):
                return self.properties.__setitem__(name, value)

            # If it's a function, call it...
            elif isinstance(expected_type, types.FunctionType):
                try:
                    value = expected_type(value)
                except Exception:
                    sys.stderr.write(
                        "%s: %s.%s function validator '%s' threw "
                        "exception:\n"
                        % (self.__class__, self.title, name, expected_type.__name__)
                    )
                    raise
                return self.properties.__setitem__(name, value)

            # If it's a list of types, check against those types...
            elif isinstance(expected_type, list):
                # If we're expecting a list, then make sure it is a list
                if not isinstance(value, list):
                    self._raise_type(name, value, expected_type)

                expected_type = cast(list[Any], expected_type)

                # Special case a list of a single validation function
                if len(expected_type) == 1 and isinstance(
                    expected_type[0], types.FunctionType
                ):
                    new_value = list(map(expected_type[0], value))  # type: ignore
                    return self.properties.__setitem__(name, new_value)

                # Iterate over the list and make sure it matches our
                # type checks (as above accept AWSHelperFn because
                # we can't do the validation ourselves)
                for v in cast(List[Any], value):
                    if not isinstance(v, tuple(expected_type)) and not isinstance(
                        v, AWSHelperFn
                    ):
                        self._raise_type(name, v, expected_type)
                # Validated so assign it
                return self.properties.__setitem__(name, value)

            # Final validity check, compare the type of value against
            # expected_type which should now be either a single type or
            # a tuple of types.
            elif isinstance(value, cast(type, expected_type)):
                return self.properties.__setitem__(name, value)
            else:
                self._raise_type(name, value, expected_type)

        type_name = getattr(self, "resource_type", self.__class__.__name__)

        if type_name == "AWS::CloudFormation::CustomResource" or type_name.startswith(
            "Custom::"
        ):
            # Add custom resource arguments to the dict without any further
            # validation. The properties of a CustomResource is not known.
            return self.properties.__setitem__(name, value)

        raise AttributeError(
            "%s object does not support attribute %s" % (type_name, name)
        )

    def _raise_type(self, name: str, value: Any, expected_type: Any) -> NoReturn:
        raise TypeError(
            "%s: %s.%s is %s, expected %s"
            % (self.__class__, self.title, name, type(value), expected_type)
        )

    def validate_title(self) -> None:
        names = valid_loop_names if self.allow_loop_placeholders else valid_names
        if not self.title or not names.match(self.title):
            raise ValueError('Name "%s" not alphanumeric' % self.title)

    def validate(self) -> None:
        pass

    def no_validation(self: __BaseAWSObjectTypeVar) -> __BaseAWSObjectTypeVar:
        self.do_validation = False
        return self

    def to_dict(self, validation: bool = True) -> Dict[str, Any]:
        if validation and self.do_validation:
            self._validate_props()
            self.validate()

        if self.properties:
            return encode_to_dict(self.resource)
        elif hasattr(self, "resource_type"):
            d: Dict[str, Any] = {}
            for k, v in self.resource.items():
                if k != "Properties":
                    d[k] = v
            return d
        else:
            return {}

    def to_json(
        self,
        *,
        indent: Optional[int] = 4,
        sort_keys: bool = True,
        validation: bool = True,
    ) -> str:
        """Object as JSON."""
        return json.dumps(
            self.to_dict(validation=validation), indent=indent, sort_keys=sort_keys
        )

    @classmethod
    def _from_dict(
        cls: Type[__BaseAWSObjectTypeVar], title: Optional[str] = None, **kwargs: Any
    ) -> __BaseAWSObjectTypeVar:
        props: Dict[str, Any] = {}
        for prop_name, value in kwargs.items():
            try:
                prop_attrs = cls.props[prop_name]
            except KeyError:
                raise AttributeError(
                    "Object type %s does not have a "
                    "%s property." % (cls.__name__, prop_name)
                )
            prop_type = prop_attrs[0]
            value = kwargs[prop_name]
            is_aws_object = is_aws_object_subclass(prop_type)
            if is_aws_object:
                if not isinstance(value, collections.abc.Mapping):
                    raise ValueError(
                        "Property definition for %s must be "
                        "a Mapping type" % prop_name
                    )
                value = cast(BaseAWSObject, prop_type)._from_dict(None, **value)

            if isinstance(prop_type, list):
                if not isinstance(value, list):
                    raise TypeError("Attribute %s must be a " "list." % prop_name)
                new_value: List[Any] = []
                for v in cast(List[Any], value):
                    new_v = v
                    if is_aws_object_subclass(prop_type[0]):
                        if not isinstance(v, collections.abc.Mapping):
                            raise ValueError(
                                "Property definition for %s must be "
                                "a list of Mapping types" % prop_name
                            )
                        new_v = cast(BaseAWSObject, prop_type[0])._from_dict(None, **v)
                    new_value.append(new_v)
                value = new_value
            props[prop_name] = value
        if title:
            return cls(title, **props)
        return cls(**props)

    @classmethod
    def from_dict(
        cls: Type[__BaseAWSObjectTypeVar], title: str, d: Dict[str, Any]
    ) -> __BaseAWSObjectTypeVar:
        return cls._from_dict(title, **d)

    def _validate_props(self) -> None:
        for k, (_, required) in self.props.items():
            if required and k not in self.properties:
                rtype = getattr(self, "resource_type", type(self))
                title = getattr(self, "title")
                msg = "Resource %s required in type %s" % (k, rtype)
                if title:
                    msg += " (title: %s)" % title
                raise ValueError(msg)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, self.__class__):
            return self.title == other.title and self.to_json(
                validation=False
            ) == other.to_json(validation=False)
        if isinstance(other, dict):
            return {"title": self.title, **self.to_dict()} == other
        return NotImplemented

    def __ne__(self, other: object) -> bool:
        return not self == other

    def __hash__(self) -> int:
        return hash(json.dumps({"title": self.title, **self.to_dict()}, indent=0))


class AWSObject(BaseAWSObject):
    allow_loop_placeholders = True
    dictname = "Properties"

    def ref(self) -> Ref:
        return Ref(self)

    Ref = ref

    def get_att(self, value: str) -> GetAtt:
        return GetAtt(self, value)

    GetAtt = get_att


class AWSDeclaration(BaseAWSObject):
    """
    Used for CloudFormation Resource Property objects
    http://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/
    aws-product-property-reference.html
    """

    def __init__(self, title: str, **kwargs: Any) -> None:
        super().__init__(title, **kwargs)

    def ref(self) -> Ref:
        return Ref(self)

    Ref = ref


class AWSProperty(BaseAWSObject):
    """
    Used for CloudFormation Resource Property objects
    http://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/
    aws-product-property-reference.html
    """

    dictname = None

    def __init__(self, title: Optional[str] = None, **kwargs: Any) -> None:
        super().__init__(title, **kwargs)


class AWSAttribute(BaseAWSObject):
    """
    Used for CloudFormation Resource Attribute objects
    http://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/
    aws-product-attribute-reference.html
    """

    dictname = None

    def __init__(self, title: Optional[str] = None, **kwargs: Any) -> None:
        super().__init__(title, **kwargs)


def validate_delimiter(delimiter: object) -> None:
    if not isinstance(delimiter, str):
        raise ValueError("Delimiter must be a String, %s provided" % type(delimiter))


def validate_pausetime(pausetime: str) -> str:
    if not pausetime.startswith("PT"):
        raise ValueError("PauseTime should look like PT#H#M#S")
    return pausetime


class AWSHelperFn:
    data: Any

    def getdata(self, data: object) -> Any:
        if isinstance(data, BaseAWSObject):
            return title_reference(data.title)
        else:
            return data

    def to_dict(self) -> Any:
        return encode_to_dict(self.data)  # type: ignore

    def to_json(self, *, indent: Optional[int] = 4, sort_keys: bool = True) -> str:
        """Object as JSON."""
        return json.dumps(self.to_dict(), indent=indent, sort_keys=sort_keys)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, self.__class__):
            return self.to_json() == other.to_json()
        if isinstance(other, (dict, list)):
            return self.to_dict() == other
        return NotImplemented

    def __hash__(self) -> int:
        return hash(self.to_json(indent=0))

    def __ne__(self, other: object) -> bool:
        return not self == other


class GenericHelperFn(AWSHelperFn):
    """Used as a fallback for the template generator"""

    def __init__(self, data: Any):
        self.data = self.getdata(data)


class Base64(AWSHelperFn):
    def __init__(self, data: Any) -> None:
        self.data = {"Fn::Base64": data}


class FindInMap(AWSHelperFn):
    def __init__(
        self,
        mapname: object,
        toplevelkey: object,
        secondlevelkey: object,
        defaultvalue: Optional[object] = None,
    ) -> None:
        find_in_map_details = [self.getdata(mapname), toplevelkey, secondlevelkey]

        if defaultvalue is not None:
            find_in_map_details.append({"DefaultValue": defaultvalue})

        self.data = {"Fn::FindInMap": find_in_map_details}


class GetAtt(AWSHelperFn):
    def __init__(self, logicalName: object, attrName: object) -> None:  # noqa: N803
        self.data = {"Fn::GetAtt": [self.getdata(logicalName), attrName]}


class Cidr(AWSHelperFn):
    def __init__(
        self, ipblock: object, count: object, sizemask: Optional[object] = None
    ) -> None:
        if sizemask:
            self.data = {"Fn::Cidr": [ipblock, count, sizemask]}
        else:
            self.data = {"Fn::Cidr": [ipblock, count]}


class GetAZs(AWSHelperFn):
    def __init__(self, region: object = "") -> None:
        self.data = {"Fn::GetAZs": region}


class If(AWSHelperFn):
    def __init__(self, cond: object, true: object, false: object) -> None:
        self.data = {"Fn::If": [self.getdata(cond), true, false]}


class Equals(AWSHelperFn):
    def __init__(self, value_one: object, value_two: object) -> None:
        self.data = {"Fn::Equals": [value_one, value_two]}


class And(AWSHelperFn):
    def __init__(self, cond_one: object, cond_two: object, *conds: object) -> None:
        self.data = {"Fn::And": [cond_one, cond_two] + list(conds)}


class Or(AWSHelperFn):
    def __init__(self, cond_one: object, cond_two: object, *conds: object) -> None:
        self.data = {"Fn::Or": [cond_one, cond_two] + list(conds)}


class Not(AWSHelperFn):
    def __init__(self, cond: object) -> None:
        self.data = {"Fn::Not": [self.getdata(cond)]}


class Join(AWSHelperFn):
    def __init__(self, delimiter: object, values: object) -> None:
        validate_delimiter(delimiter)
        self.data = {"Fn::Join": [delimiter, values]}


class Split(AWSHelperFn):
    def __init__(self, delimiter: object, values: object) -> None:
        validate_delimiter(delimiter)
        self.data = {"Fn::Split": [delimiter, values]}


class Sub(AWSHelperFn):
    def __init__(
        self,
        input_str: object,
        dict_values: Optional[Dict[str, Any]] = None,
        **values: Any,
    ) -> None:
        # merge dict
        if dict_values:
            values.update(dict_values)
        self.data = {"Fn::Sub": [input_str, values] if values else input_str}


class ToJsonString(AWSHelperFn):
    """Convert an object or array to JSON with the AWS::LanguageExtensions transform."""

    def __init__(self, data: object) -> None:
        self.data = {"Fn::ToJsonString": data}


class Length(AWSHelperFn):
    """Count the elements of an array with the AWS::LanguageExtensions transform."""

    def __init__(self, data: object) -> None:
        self.data = {"Fn::Length": data}


class ForEach(AWSHelperFn):
    """
    An Fn::ForEach loop from the AWS::LanguageExtensions transform.

    Create one with Template.foreach(), or ForEach.foreach() for a nested
    loop, then add the entries to repeat with add_resource(), add_output()
    or add_condition(). Their titles use the loop identifier, as in
    "Queue${Name}". Loop names must be unique across the template, so a loop
    holds one section, set by the first entry added to it.
    """

    SECTIONS: Final[Tuple[str, ...]] = ("Conditions", "Outputs", "Resources")

    def __init__(
        self,
        template: Template,
        parent: Optional[ForEach],
        name: str,
        identifier: str,
        collection: object,
    ) -> None:
        if not valid_names.match(name):
            raise ValueError('Loop name "%s" not alphanumeric' % name)
        if not valid_names.match(identifier):
            raise ValueError('Loop identifier "%s" not alphanumeric' % identifier)
        template._add_loop_name(name)  # pyright: ignore[reportPrivateUsage]
        self.template = template
        self.parent = parent
        self.name = name
        self.identifier = identifier
        self.collection = collection
        self.fragment: Dict[str, Any] = {}
        self._section: Optional[str] = None
        self.data = [identifier, collection, self.fragment]

    def __enter__(self) -> ForEach:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    @property
    def key(self) -> str:
        return FOREACH_PREFIX + self.name

    @property
    def section(self) -> Optional[str]:
        """The template section this loop belongs to, once known."""
        if self.parent is not None:
            return self.parent.section
        return self._section

    def _set_section(self, section: str) -> None:
        if self.parent is not None:
            self.parent._set_section(section)
        elif self._section is None:
            self._section = section
        elif self._section != section:
            raise ValueError(
                f'Loop "{self.name}" holds {self._section}, so it can\'t also hold '
                f"{section}; loop names must be unique across the template, so "
                "use a separate loop"
            )

    def _identifiers(self) -> Set[str]:
        identifiers = {self.identifier}
        if self.parent is not None:
            identifiers |= self.parent._identifiers()
        return identifiers

    def _add(self, section: str, key: Optional[str], value: Any) -> None:
        key = cast(str, key)
        used = set(loop_placeholder.findall(key))
        if self.identifier not in used:
            raise ValueError(
                f'"{key}" must use the loop identifier ${{{self.identifier}}}'
            )
        unknown = used - self._identifiers()
        if unknown:
            raise ValueError(
                f'"{key}" uses {", ".join(sorted(unknown))}, which no enclosing '
                "loop defines"
            )
        if key in self.fragment:
            self.template.handle_duplicate_key(key)
        self._set_section(section)
        self.fragment[key] = value

    def add_resource(self, resource: __ResourceTypeVar) -> __ResourceTypeVar:
        for r in resource if isinstance(resource, list) else [resource]:
            self._add("Resources", r.title, r)
        return resource

    def add_output(self, output: __OutputTypeVar) -> __OutputTypeVar:
        for o in output if isinstance(output, list) else [output]:
            self._add("Outputs", o.title, o)
        return output

    def add_condition(self, name: str, condition: AWSHelperFn) -> str:
        self._add("Conditions", name, condition)
        return name

    def foreach(self, name: str, identifier: str, collection: object) -> ForEach:
        """Add a loop nested inside this one."""
        loop = ForEach(self.template, self, name, identifier, collection)
        self.fragment[loop.key] = loop
        return loop

    def to_dict(self) -> Any:
        if not self.fragment:
            raise ValueError(f'Loop "{self.name}" is empty')
        return super().to_dict()


class Name(AWSHelperFn):
    def __init__(self, data: object) -> None:
        self.data = self.getdata(data)


class Select(AWSHelperFn):
    def __init__(self, indx: object, objects: object) -> None:
        self.data = {"Fn::Select": [indx, objects]}


class Ref(AWSHelperFn):
    def __init__(self, data: object) -> None:
        self.data = {"Ref": self.getdata(data)}

    def __eq__(self, other: Any) -> bool:
        if isinstance(other, self.__class__):
            return self.data == other.data
        return list(self.data.values())[0] == other

    def __hash__(self) -> int:
        return hash(list(self.data.values())[0])


# The type of the props dict
PropsDictType = Dict[
    str,
    Tuple[
        Union[
            str,
            AWSProperty,
            AWSHelperFn,
            Callable[[Any], Any],
            Dict[str, Any],
            List[Any],
            Tuple[type, ...],
        ],
        bool,
    ],
]

# Pseudo Parameter Ref's
AccountId = Ref(AWS_ACCOUNT_ID)
NotificationARNs = Ref(AWS_NOTIFICATION_ARNS)
NoValue = Ref(AWS_NO_VALUE)
Partition = Ref(AWS_PARTITION)
Region = Ref(AWS_REGION)
StackId = Ref(AWS_STACK_ID)
StackName = Ref(AWS_STACK_NAME)
URLSuffix = Ref(AWS_URL_SUFFIX)


class Condition(AWSHelperFn):
    def __init__(self, data: object) -> None:
        self.data = {"Condition": self.getdata(data)}


class ImportValue(AWSHelperFn):
    def __init__(self, data: object) -> None:
        self.data = {"Fn::ImportValue": data}


class GetStackOutput(AWSHelperFn):
    def __init__(
        self,
        StackName: object,  # noqa: N803
        OutputName: object,  # noqa: N803
        Region: Optional[object] = None,  # noqa: N803
        RoleArn: Optional[object] = None,  # noqa: N803
    ) -> None:
        params: Dict[str, Any] = {
            "StackName": StackName,
            "OutputName": OutputName,
        }
        if Region is not None:
            params["Region"] = Region
        if RoleArn is not None:
            params["RoleArn"] = RoleArn
        self.data = {"Fn::GetStackOutput": params}


class Tag(AWSHelperFn):
    def __init__(self, k: object, v: object) -> None:
        self.data = {
            "Key": k,
            "Value": v,
        }


class Tags(AWSHelperFn):
    tags: List[Union[AWSHelperFn, Dict[Any, Any]]]

    def __init__(self, *args: object, **kwargs: Any):
        self.tags = []
        tag_dict: Dict[Any, Any]
        if not args:
            # Assume kwargs variant
            tag_dict = kwargs
        else:
            tag_dict = {}
            for arg in args:
                # Validate argument passed in is an AWSHelperFn or...
                if isinstance(arg, AWSHelperFn):
                    self.tags.append(arg)
                # Validate argument passed in is a dict
                elif isinstance(arg, dict):
                    tag_dict.update(cast(Dict[str, Any], arg))
                else:
                    raise TypeError(
                        "Tags needs to be either kwargs, dict, or AWSHelperFn"
                    )

        def add_tag(
            tag_list: List[Union[AWSHelperFn, Dict[Any, Any]]], k: object, v: object
        ):
            tag_list.append(
                {
                    "Key": k,
                    "Value": v,
                }
            )

        # Detect and handle non-string Tag items which do not sort in Python3
        if all(isinstance(k, str) for k in tag_dict):
            for k, v in sorted(tag_dict.items()):
                add_tag(self.tags, k, v)
        else:
            for k, v in tag_dict.items():
                add_tag(self.tags, k, v)

    # allow concatenation of the Tags object via '+' operator
    def __add__(self, newtags: Tags) -> Tags:
        newtags.tags = self.tags + newtags.tags
        return newtags

    def to_dict(self) -> List[Any]:
        return [encode_to_dict(tag) for tag in self.tags]

    @classmethod
    def from_dict(cls, title: Optional[str] = None, **kwargs: Any):
        return cls(**kwargs)


__OutputTypeVar = TypeVar("__OutputTypeVar", "Output", List["Output"])
__ParameterTypeVar = TypeVar("__ParameterTypeVar", "Parameter", List["Parameter"])
__ResourceTypeVar = TypeVar(
    "__ResourceTypeVar", bound=Union[BaseAWSObject, List[BaseAWSObject]]
)
__UpdateTypeVar = TypeVar(
    "__UpdateTypeVar",
    bound=Union[BaseAWSObject, List[BaseAWSObject], List["Output"], List["Parameter"]],
)


class Template:
    from troposphere.serverless import Globals

    conditions: Dict[str, Union[AWSHelperFn, Condition]]
    description: Optional[str]
    globals: Optional[Globals]
    mappings: Dict[str, Dict[str, Any]]
    metadata: Dict[str, Any]
    outputs: Dict[str, Output]
    parameters: Dict[str, Parameter]
    props: Dict[str, Tuple[type, bool]] = {
        "AWSTemplateFormatVersion": (str, False),
        "Transform": (str, False),
        "Description": (str, False),
        "Parameters": (dict, False),
        "Mappings": (dict, False),
        "Resources": (dict, False),
        "Globals": (Globals, False),
        "Outputs": (dict, False),
        "Rules": (dict, False),
    }
    resources: Dict[str, AWSObject]
    rules: Dict[str, Any]
    transform: Optional[Union[List[object], str]]
    version: Optional[str]

    def __init__(
        self,
        Description: Optional[str] = None,
        Metadata: Optional[Dict[str, Any]] = None,
    ):  # noqa: N803
        self.description = Description
        self.metadata = {} if Metadata is None else Metadata
        self.conditions = {}
        self.loops: List[ForEach] = []
        self._loop_names: Set[str] = set()
        self.mappings = {}
        self.outputs = {}
        self.parameters = {}
        self.resources = {}
        self.rules = {}
        self.globals = None
        self.version = None
        self.transform = None

    def set_description(self, description: str) -> None:
        self.description = description

    def set_metadata(self, metadata: Dict[str, Any]) -> None:
        self.metadata = metadata

    def add_condition(self, name: str, condition: AWSHelperFn) -> str:
        self._check_title(name, "add_condition")
        self.conditions[name] = condition
        return name

    def _check_title(self, title: Optional[str], method: str) -> None:
        if title and loop_placeholder.search(title):
            raise ValueError(
                f'"{title}" uses a loop placeholder outside an Fn::ForEach loop; '
                f"add it with ForEach.{method}()"
            )

    def _check_titles(
        self, values: Union[BaseAWSObject, List[Any]], method: str
    ) -> None:
        items: List[BaseAWSObject] = values if isinstance(values, list) else [values]
        for v in items:
            self._check_title(v.title, method)
            if method == "add_resource" and v.title in self._loop_names:
                raise ValueError(
                    f'Resource "{v.title}" conflicts with an Fn::ForEach loop name'
                )

    def _add_loop_name(self, name: str) -> None:
        if name in self._loop_names:
            raise ValueError(f'duplicate Fn::ForEach loop name "{name}"')
        if name in self.resources:
            raise ValueError(f'Loop name "{name}" conflicts with a resource')
        self._loop_names.add(name)

    def foreach(self, name: str, identifier: str, collection: object) -> ForEach:
        """
        Add an Fn::ForEach loop, which needs the AWS::LanguageExtensions
        transform. Loop over collection, a list of strings or a Ref to a
        CommaDelimitedList, and refer to each item as ${identifier}.
        """
        loop = ForEach(self, None, name, identifier, collection)
        self.loops.append(loop)
        return loop

    def handle_duplicate_key(self, key: Optional[str]) -> NoReturn:
        raise ValueError('duplicate key "%s" detected' % key)

    def _update(self, d: Dict[Any, Any], values: __UpdateTypeVar) -> __UpdateTypeVar:
        if isinstance(values, list):
            for v in values:
                if v.title in d:
                    self.handle_duplicate_key(v.title)
                d[v.title] = v
        else:
            if values.title in d:
                self.handle_duplicate_key(values.title)
            d[values.title] = values
        return values

    def add_output(self, output: __OutputTypeVar) -> __OutputTypeVar:
        self._check_titles(output, "add_output")
        if len(self.outputs) >= MAX_OUTPUTS:
            raise ValueError("Maximum outputs %d reached" % MAX_OUTPUTS)
        return self._update(self.outputs, output)

    def add_mapping(self, name: str, mapping: Dict[str, Any]) -> None:
        if len(self.mappings) >= MAX_MAPPINGS:
            raise ValueError("Maximum mappings %d reached" % MAX_MAPPINGS)
        if name not in self.mappings:
            self.mappings[name] = {}
        self.mappings[name].update(mapping)

    def add_parameter(self, parameter: __ParameterTypeVar) -> __ParameterTypeVar:
        if len(self.parameters) >= MAX_PARAMETERS:
            raise ValueError("Maximum parameters %d reached" % MAX_PARAMETERS)
        return self._update(self.parameters, parameter)

    def get_or_add_parameter(self, parameter: Parameter) -> Parameter:
        if parameter.title in self.parameters:
            return self.parameters[parameter.title]
        else:
            self.add_parameter(parameter)
        return parameter

    def add_resource(self, resource: __ResourceTypeVar) -> __ResourceTypeVar:
        self._check_titles(resource, "add_resource")
        if len(self.resources) >= MAX_RESOURCES:
            raise ValueError("Maximum number of resources %d reached" % MAX_RESOURCES)
        return self._update(self.resources, resource)

    def add_rule(self, name: str, rule: object) -> None:
        """
        Add a Rule to the template to enforce extra constraints on the
        parameters. As of June 2019 rules are undocumented in CloudFormation
        but have the same syntax and behaviour as in ServiceCatalog:
        https://docs.aws.amazon.com/servicecatalog/latest/adminguide/reference-template_constraint_rules.html

        :param rule: a dict with 'Assertions' (mandatory) and 'RuleCondition'
                     (optional) keys
        """
        # TODO: check maximum number of Rules, and enforce limit.
        if name in self.rules:
            self.handle_duplicate_key(name)
        self.rules[name] = rule

    def set_version(self, version: Optional[str] = None) -> None:
        if version:
            self.version = version
        else:
            self.version = "2010-09-09"

    def set_transform(self, transform: Union[List[object], str]) -> None:
        from troposphere.serverless import SERVERLESS_TRANSFORM

        if self.globals and transform != SERVERLESS_TRANSFORM:
            raise ValueError(
                "Cannot set transform to non-Serverless while using Globals"
            )
        self.transform = transform

    def set_globals(self, globals: Globals) -> None:
        from troposphere.serverless import SERVERLESS_TRANSFORM

        if self.transform != SERVERLESS_TRANSFORM:
            raise ValueError(
                f"Cannot set Globals for non-Serverless template (set transform to '{SERVERLESS_TRANSFORM}' first)"
            )
        self.globals = globals

    def to_dict(self) -> Dict[str, Any]:
        t: dict[str, Any] = {}
        if self.description:
            t["Description"] = self.description
        if self.metadata:
            t["Metadata"] = self.metadata
        loops: Dict[str, Dict[str, ForEach]] = {s: {} for s in ForEach.SECTIONS}
        for loop in self.loops:
            if loop.section is None:
                raise ValueError(f'Loop "{loop.name}" is empty')
            loops[loop.section][loop.key] = loop
        conditions = {**self.conditions, **loops["Conditions"]}
        if conditions:
            t["Conditions"] = conditions
        if self.mappings:
            t["Mappings"] = self.mappings
        outputs = {**self.outputs, **loops["Outputs"]}
        if outputs:
            t["Outputs"] = outputs
        if self.parameters:
            t["Parameters"] = self.parameters
        if self.version:
            t["AWSTemplateFormatVersion"] = self.version
        if self.transform:
            t["Transform"] = self.transform
        if self.rules:
            t["Rules"] = self.rules
        if self.globals:
            t["Globals"] = self.globals
        t["Resources"] = {**self.resources, **loops["Resources"]}

        return encode_to_dict(t)

    def set_parameter_label(self, parameter: Union[Parameter, str], label: str) -> None:
        """
        Sets the Label used in the User Interface for the given parameter.
        :type parameter: str or Parameter
        :type label: str
        """
        labels = self.metadata.setdefault(
            "AWS::CloudFormation::Interface", {}
        ).setdefault("ParameterLabels", {})

        if isinstance(parameter, BaseAWSObject):
            labels[parameter.title] = {"default": label}
        else:
            labels[parameter] = {"default": label}

    def add_parameter_to_group(
        self, parameter: Union[Parameter, str], group_name: str
    ) -> str:
        """
        Add a parameter under a group (created if needed).
        :type parameter: str or Parameter
        :type group_name: str
        """
        groups = self.metadata.setdefault(
            "AWS::CloudFormation::Interface", {}
        ).setdefault("ParameterGroups", [])

        # Check if group_name already exists
        existing_group: Optional[Dict[str, Any]] = None
        for group in groups:
            if group["Label"]["default"] == group_name:
                existing_group = group
                break

        if existing_group is None:
            existing_group = {
                "Label": {"default": group_name},
                "Parameters": [],
            }
            groups.append(existing_group)

        if isinstance(parameter, BaseAWSObject):
            existing_group["Parameters"].append(parameter.title)
        else:
            existing_group["Parameters"].append(parameter)

        return group_name

    def to_json(
        self,
        indent: Optional[int] = 1,
        sort_keys: bool = True,
        separators: Tuple[str, str] = (",", ": "),
    ) -> str:
        return json.dumps(
            self.to_dict(), indent=indent, sort_keys=sort_keys, separators=separators
        )

    def to_yaml(
        self, clean_up: bool = False, long_form: bool = False, sort_keys: bool = True
    ) -> str:
        return cfn_flip.to_yaml(  # type: ignore
            self.to_json(sort_keys=sort_keys), clean_up=clean_up, long_form=long_form
        )

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Template):
            return self.to_json() == other.to_json()
        else:
            return NotImplemented

    def __ne__(self, other: object) -> bool:
        return not self == other

    def __hash__(self) -> int:
        return hash(self.to_json())


class Export(AWSHelperFn):
    def __init__(self, name: Union[str, AWSHelperFn]) -> None:
        self.data = {
            "Name": name,
        }


class Output(AWSDeclaration):
    allow_loop_placeholders = True
    props = {
        "Description": (str, False),
        "Export": (Export, False),
        "Value": (str, True),
    }

    def add_to_template(self) -> None:
        # Bound it to template if we know it
        if self.template is not None:
            self.template.add_output(self)


class Parameter(AWSDeclaration):
    STRING_PROPERTIES = ["AllowedPattern", "MaxLength", "MinLength"]
    NUMBER_PROPERTIES = ["MaxValue", "MinValue"]
    COMMA_DELIMITED_LIST = ["AllowedPattern"]
    props = {
        "Type": (str, True),
        "Default": ((str, int, float), False),
        "NoEcho": (bool, False),
        "AllowedValues": (list, False),
        "AllowedPattern": (str, False),
        "MaxLength": (validators.positive_integer, False),
        "MinLength": (validators.positive_integer, False),
        "MaxValue": (validators.integer, False),
        "MinValue": (validators.integer, False),
        "Description": (str, False),
        "ConstraintDescription": (str, False),
    }
    title: str | None

    def add_to_template(self) -> None:
        # Bound it to template if we know it
        if self.template is not None:
            self.template.add_parameter(self)

    def validate_title(self) -> None:
        self.title = cast(str, self.title)
        if len(self.title) > PARAMETER_TITLE_MAX:
            raise ValueError(
                "Parameter title can be no longer than "
                "%d characters" % PARAMETER_TITLE_MAX
            )
        super().validate_title()

    def validate(self) -> None:
        def check_type(t: type, v: Any) -> bool:
            try:
                t(v)
                return True
            except ValueError:
                return False

        # Validate the Default parameter value
        default = self.properties.get("Default")
        if default:
            error_str = (
                "Parameter default type mismatch: expecting "
                "type %s got %s with value %r"
            )
            # Get the Type specified and see whether the default type
            # matches (in the case of a String Type) or can be coerced
            # into one of the number formats.
            param_type = self.properties.get("Type")
            if param_type == "String" and not isinstance(default, str):
                raise ValueError(error_str % ("String", type(default), default))
            elif param_type == "Number":
                allowed = [float, int]
                # See if the default value can be coerced into one
                # of the correct types
                if not any(check_type(x, default) for x in allowed):
                    raise ValueError(error_str % (param_type, type(default), default))
            elif param_type == "List<Number>":
                if not isinstance(default, str):
                    raise ValueError(error_str % (param_type, type(default), default))
                allowed = [float, int]
                dlist = default.split(",")
                for d in dlist:
                    # Verify the split array are all numbers
                    if not any(check_type(x, d) for x in allowed):
                        raise ValueError(error_str % (param_type, type(d), dlist))

        if self.properties["Type"] == "String":
            not_allowed = [
                p for p in self.COMMA_DELIMITED_LIST if p not in self.STRING_PROPERTIES
            ] + self.NUMBER_PROPERTIES
            for p in not_allowed:
                if p in self.properties:
                    raise ValueError(
                        "%s can only be used with parameters of " "the String type." % p
                    )
        if self.properties["Type"] == "Number":
            for p in list(set(self.STRING_PROPERTIES + self.COMMA_DELIMITED_LIST)):
                if p in self.properties:
                    raise ValueError(
                        "%s can only be used with parameters of " "the Number type." % p
                    )
        if self.properties["Type"] == "CommaDelimitedList":
            not_allowed = [
                p for p in self.STRING_PROPERTIES if p not in self.COMMA_DELIMITED_LIST
            ] + self.NUMBER_PROPERTIES
            for p in not_allowed:
                if p in self.properties:
                    raise ValueError(
                        "%s can only be used with parameters of "
                        "the CommaDelimitedList type." % p
                    )
