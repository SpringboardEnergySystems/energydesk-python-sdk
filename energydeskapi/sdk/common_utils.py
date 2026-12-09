import logging
from enum import Enum
from os.path import join, dirname
from typing import Optional, TypeVar, Any, AnyStr, Callable

from dotenv import load_dotenv
import environ
import json
import re
import os
from energydeskapi.sdk.datetime_utils import convert_loc_datetime_to_utcstr
from energydeskapi.sdk.api_connection import ApiConnection
logger = logging.getLogger(__name__)

def get_environment_value(parameter: str, default: str) -> str:
    env = environ.Env()
    outvalue = default
    if parameter in os.environ:
        outvalue = env(parameter)
    return outvalue

def check_fix_date2str(dt):
    if dt is None:
        return None
    if isinstance(dt, str):
        return dt
    return convert_loc_datetime_to_utcstr(dt)

def load_env(current_dir: AnyStr) -> None:
    """ Loads environment file
    """
    logging.info("Loading environment from "+ str(current_dir))
    if current_dir is None:
        current_dir=dirname(__file__)
    dotenv_path = join(current_dir, '.env')
    logger.info("Env file" + str(dotenv_path))
    load_dotenv(dotenv_path, override=True)


def remove_alpha_num(indata):
    return re.sub("[^0-9]", "", str(indata))

def init_api(current_dir=None):
    load_env(current_dir)
    env = environ.Env()
    if 'ENERGYDESK_TOKEN' in env:
        tok = env.str('ENERGYDESK_TOKEN')
    else:
        tok=None
    url= env.str('ENERGYDESK_URL')
    logger.info("Using url {} and token {}".format(url, tok))
    api_conn=ApiConnection(url)
    api_conn.set_token(tok, "Token")
    return api_conn

def init_api_from_environment():
    env = environ.Env()
    tok=None if not 'ENERGYDESK_TOKEN' in env else env.str('ENERGYDESK_TOKEN')
    url=None if not 'ENERGYDESK_URL' in env else env.str('ENERGYDESK_URL')
    api_conn=ApiConnection(url)
    api_conn.set_token(tok, "Token")
    return api_conn

#For input from apps using eithe enum, int or str representing the same enumeration
def parse_enum_type(etype: Any) -> Any:
    if isinstance(etype, int) :
        return etype
    elif isinstance(etype, str) :
        return int(etype)
    else:
        return etype.value


# Given a REST entity url https://.../..././/object/x/  will return thee X value
def key_from_url(url: str) -> int:
    if url is None:
        return 0
    cols=url.split("/")
    try:
        return int(cols[-2:-1][0])
    except:
        return 0

def finalpart_from_url(url: str) -> str:
    if url is None:
        return ""
    cols=url.split("/")
    try:
        return cols[-2:-1][0]
    except:
        return ""

def parse_bool(value: str) -> bool:
    value_lower = value.lower()
    if value_lower in ("true", "yes", "1", "on"):
        return True
    elif value_lower in ("false", "no", "0", "off"):
        return False
    else:
        raise ValueError(f"Invalid boolean value: {value}")

def safe_prepare_json(json_input):  #If type is json string load as json
    import jsonfield
    if type(json_input)==str or type(json_input)==jsonfield.json.JSONString:
        json_input=json.loads(json_input)
    return json_input

def dict_compare(d1: dict, d2: dict, ignore_fields: list[str]=[]):
    d1_keys = set(d1.keys())
    d2_keys = set(d2.keys())
    for el in ignore_fields:
        d1_keys.discard(el)
        d2_keys.discard(el)
    shared_keys = d1_keys.intersection(d2_keys)
    added = d1_keys - d2_keys
    removed = d2_keys - d1_keys
    modified = {o : (d1[o], d2[o]) for o in shared_keys if d1[o] != d2[o]}
    same = set(o for o in shared_keys if d1[o] == d2[o])
    return added, removed, modified, same


import importlib

def load_class_from_string(full_class_string: str) -> Any:
    """
    Dynamically loads a class from a string representation.
    e.g., "my_package.my_module.MyClass"
    """
    try:
        module_path, class_name = full_class_string.rsplit('.', 1)
        module = importlib.import_module(module_path)
        class_obj = getattr(module, class_name)
        return class_obj
    except (ImportError, AttributeError) as e:
        print(f"Error loading class '{full_class_string}': {e}")
        return None

T = TypeVar('T')
def optional_to_list(optional: Optional[T]) -> list[T]:
    return [optional] if optional is not None else []

def not_nones_in_list(ls: list[Optional[T]]) -> list[T]:
    return [v for v in ls if v is not None]

def not_nones_in_dict_values(dc: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in dc.items() if v is not None}

def split_in_chunks(items: list[T], size: int) -> list[list[T]]:
    return [items[i:i + size] for i in range(0, len(items), size)]

def flatten_nested2_list(nested_list: list[list[T]]) -> list[T]:
    return [item for simple_lost in nested_list for item in simple_lost]


O = TypeVar("O")
R = TypeVar("R")

# applies the function to the optional value if it is not None, otherwise returns None
def optional_map(opt: Optional[O], fn: Callable[[O], R]) -> Optional[R]:
    return fn(opt) if opt is not None else None

# applies the function to the optional value if it is not None, otherwise returns the default value
def optional_map_or(opt: Optional[O], fn: Callable[[O], R], default: R) -> R:
    return fn(opt) if opt is not None else default

E = TypeVar("E", bound=Enum)

def enums_to_values(enums: list[E]) -> list[Any]:
    return [e.value for e in enums]