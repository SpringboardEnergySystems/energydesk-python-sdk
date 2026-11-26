import json
import logging
from typing import Dict, Any, Optional, cast

import pandas as pd

from energydeskapi.assets.assets_api import AssetsApi
from energydeskapi.customers.customers_api import CustomersApi
from energydeskapi.customers.users_api import UsersApi
from energydeskapi.marketdata.markets_api import MarketsApi
from energydeskapi.marketdata.products_api import ProductHelper
from energydeskapi.portfolios.tradingbooks_api import TradingBooksApi
from energydeskapi.sdk.api_connection import ApiConnection
from energydeskapi.sdk.common_utils import check_fix_date2str
from energydeskapi.sdk.common_utils import parse_enum_type, convert_loc_datetime_to_utcstr
from energydeskapi.sdk.money_utils import gen_json_money, gen_money_from_json, Money
from energydeskapi.types.contract_enum_types import QuantityTypeEnum, QuantityUnitEnum, ContractTypeEnum
from energydeskapi.types.market_enum_types import DeliveryTypeEnum, ProfileTypeEnum

logger = logging.getLogger(__name__)

class Contract:
    """ Class for contracts

    """
    def __init__(self,
                 external_contract_id: Optional[str]=None,
                 trading_book: Optional[int]=None,
                 contract_price: Optional[Money]=None,
                 contract_qty: Optional[float]=None,
                 trading_fee: Optional[float]=None,
                 clearing_fee: Optional[float]=None,
                 broker_fee: Optional[float]=None,
                 clearing_commission_fee: Optional[float]=None,
                 trade_date: Optional[str]=None,
                 trade_datetime: Optional[str]=None,
                 commodity_type=None,
                 instrument_type: Optional[int]=None,
                 contract_status: Optional[int]=None,
                 buy_or_sell: Optional[int]=None,
                 counterpart=None,
                 market: Optional[int]=None,
                 trader: Optional[int]=None,
                 marketplace_product=None,
                 delivery_type: Optional[int]=DeliveryTypeEnum.FINANCIAL.value,
                 profile_type: Optional[int]=ProfileTypeEnum.BASELOAD.value,
                 profile_category: Optional[str]=ProfileTypeEnum.BASELOAD.name,
                 quantity_type: Optional[int]=QuantityTypeEnum.EFFECT.value,
                 quantity_unit: Optional[str]=QuantityUnitEnum.MW.value,
                 contract_type: Optional[int]=ContractTypeEnum.NASDAQ.value,
                 asset_link=None
                 ):
        self.pk=0
        self.external_contract_id=external_contract_id
        self.contract_type=contract_type
        self.trading_book=trading_book
        self.contract_price=contract_price
        self.quantity = contract_qty
        self.trading_fee=trading_fee
        self.clearing_fee=clearing_fee
        self.broker_fee = broker_fee
        self.clearing_commission_fee = clearing_commission_fee
        self.trade_date=trade_date
        self.trade_datetime=trade_datetime
        self.quantity_unit=quantity_unit
        self.quantity_type=quantity_type
        self.commodity_type=commodity_type
        self.asset_link = asset_link
        self.profile_type=profile_type
        self.profile_category=profile_category
        self.instrument_type=instrument_type
        self.contract_status=contract_status
        self.buy_or_sell=buy_or_sell
        self.counterpart=counterpart
        self.broker = None
        self.contract_owner = None
        self.market=market
        self.trader=trader
        self.marketplace_product=marketplace_product
        self.commodity_delivery_from = None
        self.commodity_delivery_until = None
        self.product_code=None
        self.otc_multi_delivery_periods=[]
        self.certificates=[]
        self.capacity_parameters = []  # Part of contract
        self.contract_tags=[]
        self.area="SYS"
        self.commodity_profile = {}
        self.contract_profile=None

        self.spread = False
        self.otc = False
        self.delivery_type=delivery_type
        self.contract_type=contract_type
        self.contract_sub_type=contract_type  #Default
        self.contract_status_comment=""  # Default

    def update_users_company(self, apiconn: ApiConnection) -> bool:
        prof=UsersApi.get_user_profile(apiconn)
        if prof is None:
            return False
        comp=CustomersApi.get_company_from_registry_number(apiconn,prof['company_nbr'])
        if comp is None:
            return False
        self.contract_owner = comp['pk']  # Being set on contract from current user.
        return True

    def add_contract_tag(self, tag: str) -> None:
        self.contract_tags.append(tag)


    def add_otc_delivery_period(self, delivery_from, delivery_until) -> None:
        if isinstance(delivery_from, str):
            self.otc_multi_delivery_periods.append({'period_from': delivery_from,
                                    'period_until': delivery_until,
                                    'price':gen_json_money(self.contract_price),
                                    'quantity': self.quantity})
        else:
            self.otc_multi_delivery_periods.append({'period_from':convert_loc_datetime_to_utcstr(delivery_from),
                                    'period_until':convert_loc_datetime_to_utcstr(delivery_until),
                                    'price':gen_json_money(self.contract_price),
                                    'quantity': self.quantity})

    @staticmethod
    def from_simple_dict(d: Dict[str, Any]):
        c=Contract()
        c.pk=d['pk']
        c.instrument_type = d['commodity']['instrument_type']
        c.commodity_type = d['commodity']['commodity_type']
        c.profile_type = ProfileTypeEnum.BASELOAD if 'profile_type' not in d['commodity'] else d['commodity']['profile_type']#
        c.profile_category = ProfileTypeEnum.BASELOAD if d['commodity'][
                                                             'profile_category'] == "BASELOAD" else ProfileTypeEnum.PROFILE.name

        c.delivery_type = d['commodity']['delivery_type']
        c.asset_link = None if 'asset_link' not in d['commodity'] else d['commodity']['asset_link']
        c.commodity_delivery_from = check_fix_date2str(d['commodity']['delivery_from'])
        c.commodity_delivery_until = check_fix_date2str(d['commodity']['delivery_until'])
        c.market = d['commodity']['market']
        c.area = d['commodity']['area']
        c.commodity_profile = d['commodity']['commodity_profile']
        c.spread = d['commodity']['spread']
        c.otc = d['commodity']['otc']
        c.product_code = d['commodity']['product_code']
        c.contract_owner = None if 'contract_owner' not in d else d['contract_owner']
        c.external_contract_id = d['external_contract_id']
        c.trading_book = d['trading_book']
        c.trade_date = check_fix_date2str(d['trade_date'])
        c.trade_datetime = check_fix_date2str(d['trade_time'])
        c.last_update_time = check_fix_date2str(d['last_update_time'])

        c.contract_price = gen_money_from_json(d['contract_price'])
        c.quantity = d['quantity']
        c.quantity_type = QuantityTypeEnum.EFFECT.value if not 'quantity_type' in d else d['quantity_type']
        c.quantity_unit = QuantityUnitEnum.MW.value if not 'quantity_unit' in d else d['quantity_unit']
        c.contract_type=ContractTypeEnum.NASDAQ.value if not 'contract_type' in d else d['contract_type']
        c.trading_fee = gen_money_from_json(d['trading_fee'])
        c.clearing_fee = gen_money_from_json(d['clearing_fee'])
        c.broker_fee = gen_money_from_json(d['broker_fee'])
        c.clearing_commission_fee = gen_money_from_json(d['clearing_commission_fee'])
        c.contract_status = d['contract_status']
        c.buy_or_sell = d['buy_or_sell']
        c.counterpart = d['counterpart']
        c.asset_link = None if 'asset_link' not in d else d['asset_link']
        c.trader = d['trader']
        c.marketplace_product = d['marketplace_product']
        for t in d['contract_tags']:
            c.contract_tags.append(ContractTag.from_dict(t))

        c.contract_sub_type=c.contract_type if not 'contract_sub_type' in d else d['contract_sub_type']
        c.contract_status_comment=""  if not 'contract_status_comment' in d else d['contract_status_comment']
        c.broker = d['broker'] if 'broker' in d else None
        return c

    def get_simple_dict(self) -> Dict[str, Any]:
        dict = {}
        dict['pk'] = self.pk
        prod = {}
        if self.asset_link  is not None: prod['asset_link'] = self.asset_link
        if self.instrument_type is not None: prod['instrument_type'] = self.instrument_type.value
        if self.commodity_type is not None: prod['commodity_type'] = self.commodity_type.value
        if self.profile_type is not None: prod['profile_type'] = self.profile_type.value
        if self.profile_category is not None: prod['profile_category'] = str(self.profile_category)

        if self.delivery_type is not None: prod['delivery_type'] = self.delivery_type.value
        if self.commodity_delivery_from is not None: prod['delivery_from'] = self.commodity_delivery_from#check_fix_date2str(
          #  )
        if self.commodity_delivery_until is not None: prod['delivery_until'] = check_fix_date2str(
            self.commodity_delivery_until)
        if self.market is not None: prod['market'] = self.market.value
        prod['area'] = self.area
        prod['commodity_profile'] = self.commodity_profile
        prod['spread'] = self.spread
        prod['otc'] = self.otc
        if self.product_code is not None:
            prod['product_code'] = self.product_code
        else:
            prod['otc'] = True
        dict['commodity'] = prod
        dict['trade_time'] = self.trade_datetime
        #dict['contract_profile']= {} if  self.contract_profile is None else self.contract_profile
        if self.external_contract_id is not None: dict['external_contract_id'] = self.external_contract_id
        if self.trading_book is not None: dict['trading_book'] = self.trading_book
        if self.trade_date is not None: dict['trade_date'] = self.trade_date
        dict['last_update_time'] = self.trade_datetime  # convert_datime_to_utcstr(datetime.now()),
        if self.trade_datetime is not None: dict['trade_time'] = self.trade_datetime
        if self.contract_price is not None: dict['contract_price'] = gen_json_money(self.contract_price)
        if self.quantity is not None: dict['quantity'] = self.quantity
        if self.quantity_type is not None: dict['quantity_type'] = self.quantity_type.value
        if self.quantity_unit is not None: dict['quantity_unit'] = self.quantity_unit.value
        if self.trading_fee is not None: dict['trading_fee'] = gen_json_money(self.trading_fee)
        if self.clearing_fee is not None: dict['clearing_fee'] = gen_json_money(self.clearing_fee)
        if self.clearing_commission_fee is not None: dict['clearing_commission_fee'] = gen_json_money(self.clearing_commission_fee)
        if self.broker_fee is not None: dict['broker_fee'] = gen_json_money(self.broker_fee)
        if self.contract_type is not None: dict['contract_type'] = self.contract_type.value
        if self.contract_status is not None: dict['contract_status'] = self.contract_status.value

        if self.buy_or_sell is not None: dict['buy_or_sell'] = self.buy_or_sell
        if self.counterpart is not None: dict['counterpart'] = self.counterpart
        if self.broker is not None: dict['broker'] = self.broker
        if self.contract_owner is not None: dict['contract_owner'] = self.contract_owner
        if self.trader is not None: dict['trader'] = self.trader
        if self.marketplace_product is not None: dict[
            'marketplace_product'] = 0
        dict['contract_tags'] = [c.get_dict() for c in self.contract_tags]
        if len(self.otc_multi_delivery_periods) > 0:
            dict["periods"] = self.otc_multi_delivery_periods
        if len(self.certificates) > 0:
            if logger.isEnabledFor(logging.DEBUG):
                logger.info(f"Certificates {self.certificates}")
            dict["certificates"] = self.certificates

        if len(self.capacity_parameters)>0:
            dict["capacity_parameters"] = self.capacity_parameters

        if self.contract_profile is not None:
            dict["contract_profile"] = self.contract_profile.json

        if self.contract_sub_type is not None: dict["contract_sub_type"]=self.contract_sub_type
        if self.contract_status_comment is not None: dict["contract_status_comment"] = self.contract_status_comment
        if self.asset_link is not None: dict['asset_link']=self.asset_link
        return dict


    def get_dict(self, api_conn: ApiConnection) -> Dict[str, Any]:
        dict = {}
        dict['pk'] = self.pk
        prod = {}
        if self.instrument_type is not None: prod['instrument_type'] = MarketsApi.get_instrument_type_url(api_conn,self.instrument_type)
        if self.commodity_type is not None: prod['commodity_type'] = MarketsApi.get_commodity_type_url(api_conn, self.commodity_type)
        if self.profile_type is not None: prod['profile_type'] = MarketsApi.get_profile_type_url(api_conn,
                                                                                                       self.profile_type)
        if self.profile_category is not None:
            if type(self.profile_category)==str:
                prod['profile_category'] =self.profile_category
            else:
                prod['profile_category'] = str(self.profile_category.name)
        if self.asset_link is not None: prod['asset_link'] = AssetsApi.get_asset_url(api_conn, self.asset_link)

        if self.delivery_type is not None: prod['delivery_type'] = MarketsApi.get_delivery_type_url(api_conn,
                                                                                                       self.delivery_type)
        if self.commodity_delivery_from is not None:prod['delivery_from'] = check_fix_date2str(self.commodity_delivery_from)
        if self.commodity_delivery_until is not None: prod['delivery_until'] = check_fix_date2str(self.commodity_delivery_until)
        if self.market is not None: prod['market'] = MarketsApi.get_market_url(api_conn, self.market)
        prod['area']=self.area
        #dict['contract_profile'] ={} if  self.contract_profile is None else self.contract_profile
        prod['commodity_profile'] = {} if self.commodity_profile is None else self.commodity_profile
        prod['spread'] = self.spread
        prod['otc'] = self.otc
        if self.product_code is not None:
            prod['product_code'] = self.product_code
        else:
            prod['otc'] = True
        dict['commodity']=prod
        if self.external_contract_id is not None: dict['external_contract_id'] = self.external_contract_id
        if self.trading_book is not None: dict['trading_book'] = TradingBooksApi.get_tradingbook_url(api_conn,self.trading_book)
        s_trade_date=str(self.trade_date)#check_fix_date2str(self.trade_date)
        if s_trade_date is not None:
            dict['trade_date'] = s_trade_date[:10]
        #dict['last_update_time']=self.trade_datetime#convert_datime_to_utcstr(datetime.now()),
        if self.trade_datetime is not None: dict['trade_time'] = check_fix_date2str(self.trade_datetime)
        if self.contract_price is not None: dict['contract_price'] = gen_json_money(self.contract_price)
        if self.quantity is not None: dict['quantity'] = self.quantity
        if self.quantity_unit is not None: dict['quantity_unit'] = ContractsApi.get_quantity_unit_url(api_conn,
                                                                                                            self.quantity_unit)
        if self.quantity_type is not None: dict['quantity_type'] = ContractsApi.get_quantity_type_url(api_conn,
                                                                                                            self.quantity_type)
        if self.trading_fee is not None: dict['trading_fee'] = gen_json_money(self.trading_fee)
        if self.clearing_fee is not None: dict['clearing_fee'] = gen_json_money(self.clearing_fee)
        if self.broker_fee is not None: dict['broker_fee'] = gen_json_money(self.broker_fee)
        if self.clearing_commission_fee is not None: dict['clearing_commission_fee'] = gen_json_money(self.clearing_commission_fee)
        if self.contract_type is not None: dict['contract_type'] = ContractsApi.get_contract_type_url(api_conn, self.contract_type)
        if self.contract_status is not None: dict['contract_status'] = ContractsApi.get_contract_status_url(api_conn,
                                                                                                            self.contract_status)

        if self.buy_or_sell is not None: dict['buy_or_sell'] = self.buy_or_sell
        if self.contract_owner is not None: dict['contract_owner'] = CustomersApi.get_company_url(api_conn, self.contract_owner)
        if self.counterpart is not None: dict['counterpart'] = CustomersApi.get_company_url(api_conn, self.counterpart)
        if self.broker is not None: dict['broker'] = CustomersApi.get_company_url(api_conn, self.broker)
        if self.trader is not None: dict['trader'] = UsersApi.get_user_url(api_conn, self.trader)
        if self.marketplace_product==0:
            self.marketplace_product=ProductHelper().resolve_ticker(api_conn, self.product_code)
        if self.marketplace_product is not None: dict['marketplace_product'] = api_conn.get_base_url() + "/api/markets/marketproducts/" + str(
                self.marketplace_product) + "/"

        taglist=[]
        for c in self.contract_tags:
            taglist.append(c.get_dict())

        dict['contract_tags']=taglist
        if len(self.otc_multi_delivery_periods) > 0:
            dict["periods"] = self.otc_multi_delivery_periods
        cert_dicts=[]
        for c in self.certificates:
            cert_dicts.append(c.get_dict(api_conn))
        dict["certificates"] = cert_dicts

        capacity_parameters=[]
        for cap in self.capacity_parameters:
            capacity_parameters.append(cap.get_dict(api_conn))
        dict["capacity_parameters"] = capacity_parameters
        if self.contract_profile is not None:
            dict["contract_profile"] = self.contract_profile.json

        if self.contract_sub_type is not None: dict["contract_sub_type"] = self.contract_sub_type
        if self.contract_status_comment is not None: dict["contract_status_comment"] = self.contract_status_comment


        return dict


class ContractTag:
    """ Class for contract tags

    """
    def __init__(self):
        self.pk = 0
        self.tagname = None
        self.description = None
        self.is_active = False
    def get_dict(self):
        dict = {}
        dict['pk']=self.pk
        if self.tagname is not None: dict['tagname'] = self.tagname
        if self.description is not None:
            dict['description'] = self.description
        else:
            dict['tagname'] = self.description
        if self.is_active is not None: dict['is_active'] = self.is_active
        return dict

    @staticmethod
    def from_dict(d):
        ct=ContractTag()
        ct.pk=d['pk']
        ct.tagname = d['tagname']
        ct.description = d['description']
        ct.is_active = d['is_active']
        return ct

# this weill be removed before the end of 2006 in favor of the new ContractFilterShared class
class ContractFilter:
    """ Class for contract filters

    """
    def __init__(self):
        self.pk=0
        self.user=None
        self.description=None
        self.filters=None
    def get_dict(self):
        dict = {}
        dict['pk']=self.pk
        if self.user is not None: dict['user'] = self.user
        if self.description is not None: dict['description'] = self.description
        if self.filters is not None: dict['filters'] = self.filters
        return dict



class ContractFilterShared:
    """ Class for contract filters

    """
    def __init__(self):
        self.pk=0
        self.user=None
        self.description=None
        self.filters=None
        self.shared_with_groups: list[str] = []
        self.version = None
        self.updated_at = None
        self.source_filter = None
        self.source_snapshot = None
    def get_dict(self):
        dc: Dict[str, Any] = {'pk': self.pk}
        if self.user is not None: dc['user'] = self.user
        if self.description is not None: dc['description'] = self.description
        if self.filters is not None: dc['filters'] = self.filters
        if self.shared_with_groups is not None and len(self.shared_with_groups) > 0: dc['shared_with_groups'] = self.shared_with_groups
        if self.version is not None: dc['version'] = self.version
        if self.updated_at is not None: dc['updated_at'] = self.updated_at
        if self.source_filter is not None: dc['source_filter'] = self.source_filter
        if self.source_snapshot is not None: dc['source_snapshot'] = self.source_snapshot
        return dc



class ContractsApi:
    """Class for contracts in api
    """


    @staticmethod
    def upsert_contract(api_connection: ApiConnection, contract: Contract):
        """Registers contracts

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param contracts: contracts to be registered
        :type contracts: str, required
        """
        logger.info("Registering contract")
        if type(contract) is dict:
            key=contract['pk']
            contract_dict=contract
        else:
            key=contract.pk
            contract_dict=contract.get_dict(api_connection)
        logger.debug(f"Upserting contract with Key:{key}, content:{contract_dict}")
        if key>0:
            #print(json.dumps(contract.get_dict(api_connection), indent=2))
            success, returned_data, status_code, error_msg = api_connection.exec_patch_url('/api/portfoliomanager/contracts/' + str(key) + "/", contract_dict)
        else:
            logger.info(f"Create contract {contract_dict}")
            #print(json.dumps(contract.get_dict(api_connection), indent=2))
            success, returned_data, status_code, error_msg = api_connection.exec_post_url('/api/portfoliomanager/contracts/',contract_dict)
        return success, returned_data, status_code, error_msg

    @staticmethod
    def upsert_contract_tag(api_connection: ApiConnection, tag: ContractTag):
        """Registers contracts

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param tag: contract tag to be registered
        :type tag: str, required
        """
        #logger.info("Registering contract tag")
        success, returned_data, status_code, error_msg = api_connection.exec_post_url(
            '/api/portfoliomanager/contracttags/',tag.get_dict())
        return success, returned_data, status_code, error_msg

    @staticmethod
    def upsert_contract_from_dict(api_connection: ApiConnection, dict):
        """Registers contracts from dictionary

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param dict: dictionary
        :type dict: str, required
        """
        if dict['pk'] > 0:

            success, returned_data, status_code, error_msg = api_connection.exec_patch_url(
                '/api/portfoliomanager/contracts/' + str(dict['pk']) + "/", dict)
        else:

            success, returned_data, status_code, error_msg = api_connection.exec_post_url(
                '/api/portfoliomanager/contracts/', dict)
        return success, returned_data, status_code, error_msg


    @staticmethod
    def upsert_contract_filters(api_connection: ApiConnection, filter: ContractFilter|ContractFilterShared) -> tuple[bool, dict, int, str]:
        """Registers/Updates contract filters

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param filter: contract filter object
        :type filter: str
        """
        logger.info("Upserting contract filter")

        if filter.pk > 0:
            success, returned_data, status_code, error_msg = api_connection.exec_patch_url(
                '/api/portfoliomanager/contractfilters/' + str(filter.pk) + "/", filter.get_dict())
        else:
            success, returned_data, status_code, error_msg = api_connection.exec_post_url(
                '/api/portfoliomanager/contractfilters/', filter.get_dict())
        return success, returned_data, status_code, error_msg

    @staticmethod
    def delete_contract_filter(api_connection: ApiConnection, pk: int) -> tuple[bool, dict, int, str]:
        """Deletes a contract filter

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param pk: contract filter id
        :type pk: int
        """
        logger.info(f"Deleting  contract filter {pk}")
        success, returned_data, status_code, error_msg = api_connection.exec_delete_url(
            f"/api/portfoliomanager/contractfilters/{pk}/")
        return success, returned_data, status_code, error_msg

    @staticmethod
    def bulk_insert_contracts(api_connection: ApiConnection,
                          contract_list: list[Contract]):
        """Registers multiple contracts in a list. REST API does not return contracts, reducing bandwidth

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param contract_list: contracts to be registered
        :type contracts: str, required
        """
        json_list=[]
        for c in contract_list:
            contract_dict=c.get_dict(api_connection)
            logger.debug(json.dumps(contract_dict, indent=2))
            json_list.append(contract_dict)
        success, returned_data, status_code, error_msg = api_connection.exec_post_url('/api/portfoliomanager/contracts/bulkinsert/',json_list)
        return success, returned_data, status_code, error_msg

    @staticmethod
    def get_contract_type_url(api_connection: ApiConnection, contract_type_enum: ContractTypeEnum):
        """Fetches url for a contract type from enum value

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param contract_type_enum: type of contract
        :type contract_type_enum: str, required
        """
        type_pk = contract_type_enum if isinstance(contract_type_enum, int) else contract_type_enum.value
        return api_connection.get_base_url() + '/api/portfoliomanager/contracttypes/' + str(type_pk) + "/"
    @staticmethod
    def get_quantity_type_url(api_connection: ApiConnection, quantity_type_enum):
        """Fetches url for a contract type from enum value

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param quantity_type_enum: type of contract
        :type quantity_type_enum: str, required
        """
        type_pk = quantity_type_enum if isinstance(quantity_type_enum, int) else quantity_type_enum.value
        return api_connection.get_base_url() + '/api/portfoliomanager/quantitytypes/' + str(type_pk) + "/"

    @staticmethod
    def get_quantity_unit_url(api_connection: ApiConnection, quantity_unit_enum: QuantityUnitEnum):
        """Fetches url for a contract type from enum value

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param quantity_unit_enum: type of contract
        :type quantity_unit_enum: str, required
        """
        type_pk = quantity_unit_enum if isinstance(quantity_unit_enum, int) else quantity_unit_enum.value
        return api_connection.get_base_url() + '/api/portfoliomanager/quantityunits/' + str(type_pk) + "/"


    @staticmethod
    def get_contract_types(api_connection: ApiConnection, parameters: dict={}):
        """Fetches all quantity types

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        """

        json_res=api_connection.exec_get_url('/api/portfoliomanager/contracttypes/', parameters)
        if json_res is None:
            return None
        return json_res

    @staticmethod
    def get_quantity_units(api_connection: ApiConnection, parameters: dict={}):
        """Fetches all quantity units

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        """

        json_res=api_connection.exec_get_url('/api/portfoliomanager/quantityunits/', parameters)
        if json_res is None:
            return None
        return json_res

    @staticmethod
    def get_quantity_types(api_connection: ApiConnection, parameters: dict={}):
        """Fetches all quantity types

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        """

        json_res=api_connection.exec_get_url('/api/portfoliomanager/quantitytypes/', parameters)
        if json_res is None:
            return None
        return json_res

    @staticmethod
    def get_contract_type_url(api_connection: ApiConnection, contract_type_enum: ContractTypeEnum):
        """Fetches url for a contract type from enum value

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param contract_type_enum: type of contract
        :type contract_type_enum: str, required
        """
        type_pk = contract_type_enum if isinstance(contract_type_enum, int) else contract_type_enum.value
        return api_connection.get_base_url() + '/api/portfoliomanager/contracttypes/' + str(type_pk) + "/"
    @staticmethod
    def get_contract_status_url(api_connection: ApiConnection, contract_status_enum):
        """Fetches url for contract status from enum value

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param contract_status_enum: status of contract
        :type contract_status_enum: str, required
        """
        return api_connection.get_base_url() + '/api/portfoliomanager/contractstatuses/' + str(parse_enum_type(contract_status_enum)) + "/"

    @staticmethod
    def load_tradingbook_by_pk(api_connection: ApiConnection, pk: int) -> dict[str, Any]:
        """Fetches tradingbooks from pk

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param pk: personal key to a tradingbook
        :type pk: str, required
        """
        logger.info("Fetching trading books")
        json_res = api_connection.exec_get_url('/api/portfoliomanager/tradingbooks/')
        for r in json_res:
            if r['pk']==pk:
                return r
        return None

    @staticmethod
    def query_contracts(api_connection: ApiConnection, query_payload: dict={"trading_book_key":0, "last_trades_count": 10}) -> list[dict]:
        """Queries contracts

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param query_payload: payload used in query (default {"trading_book_key":0, "last_trades_count": 10})
        :type query_payload: str
        """
        logger.info("Fetching contracts")
        success, json_res, status_code, error_msg = api_connection.exec_post_url('/api/portfoliomanager/query-contracts/', query_payload)
        if logger.isEnabledFor(logging.DEBUG):
            logger.debug(f"Contracts fetched: {json_res})")
        return json_res

    @staticmethod
    def query_contracts_df(api_connection: ApiConnection, query_payload: dict={"trading_book_key":0, "last_trades_count": 10}) -> pd.DataFrame:
        """Queries contracts and displays in a dataframe

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param query_payload: personal key to a contract
        :type query_payload: str, required
        """
        logger.info("Fetching contracts")
        success, json_res, status_code, error_msg = api_connection.exec_post_url('/api/portfoliomanager/query-contracts-ext/', query_payload)
        df = pd.DataFrame(data=json_res)
        return df

    @staticmethod
    def get_contract(api_connection: ApiConnection, contract_pk: int) -> dict[str, Any]:
        """Fetches contract from pk

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param contract_pk: payload used in query (default {"trading_book_key":0, "last_trades_count": 10})
        :type contract_pk: str
        """
        logger.info("Loading contract with pk " + str(contract_pk))
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contracts/' + str(contract_pk) + "/")
        return json_res


    @staticmethod
    def get_contract_tag(api_connection: ApiConnection, pk: int) -> dict[str, Any]:
        """Fetches contract tags

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        """
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contracttags/' + str(pk) + "/")
        return json_res

    @staticmethod
    def get_contract_tags(api_connection: ApiConnection, parameters: dict={}):
        """Fetches contract tags

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        """
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contracttags/', parameters)
        return json_res

    @staticmethod
    def get_contracts_formatted(api_connection: ApiConnection, format_suburl:str, parameters: dict={}):
        """Lists contracts with a sub URL idenfitying the specific output , eg emir"""
        logger.info("Querying contracts on {}".format(format_suburl))
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contracts/' + format_suburl, parameters)
        return json_res

    @staticmethod
    def list_contracts(api_connection: ApiConnection, parameters: dict={}) -> list[dict]:
        """Lists contracts

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param parameters: parameters to filter contracts
        :type parameters: str
        """
        logger.info("Listing contracts")
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contracts', parameters)
        return json_res

    @staticmethod
    def list_contracts_embedded(api_connection: ApiConnection, parameters: dict={}) -> list[dict]:
        """Lists contracts with embedding

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param parameters: parameters to filter contracts
        :type parameters: str
        """
        logger.info("Listing contracts embedded")
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contracts/embedded/', parameters)
        return json_res

    @staticmethod
    def contracts_statistics(api_connection: ApiConnection, parameters: dict = {}) -> dict[str, dict[str, Any]]:
        logger.info("Contracts statistics")
        return cast(dict[str, dict[str, Any]], api_connection.exec_get_url('/api/portfoliomanager/contracts/statistics/', parameters))

    @staticmethod
    def get_contracts_flat(api_connection: ApiConnection, parameters: dict={}) -> list[dict]:
        logger.info("Listing contracts as flat structure")
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contracts/flat/', parameters)
        return json_res

    @staticmethod
    def get_contracts_ifs(api_connection: ApiConnection, parameters: dict={}):
        logger.info("Listing contracts as flat structure")
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contracts/ifs/', parameters)
        return json_res

    @staticmethod
    def list_contracts_csv(api_connection: ApiConnection, parameters: dict={}) -> str:
        logger.info("Listing contracts as CSV")
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contracts/csv/', parameters)
        return json_res

    @staticmethod
    def list_contracts_emir(api_connection: ApiConnection, parameters: dict={}) -> list[dict]:
        logger.info("Listing contracts on format for EMIR reporting")
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contracts/emir/', parameters)
        return json_res

    @staticmethod
    def list_contracts_xml(api_connection: ApiConnection, parameters: dict[str, Any]={}) -> str:
        """Lists contracts with embedding

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param parameters: parameters to filter contracts
        :type parameters: str
        """
        logger.info("Listing contracts as XML")
        xmlres = api_connection.exec_get_url('/api/portfoliomanager/contracts/xmlelviz/', parameters)
        return xmlres
    @staticmethod
    def list_contracts_compact(api_connection: ApiConnection, parameters: dict[str, Any]={}) -> list[dict]:
        """Lists contracts with embedding

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param parameters: parameters to filter contracts
        :type parameters: str
        """
        logger.info("Listing contracts compact")
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contracts/compact/', parameters)
        return json_res

    @staticmethod
    def get_current_counterparts(api_connection: ApiConnection, parameters: dict[str, Any]={}):
        logger.info("Listing contracts counterparts")
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contracts/counterparts/', parameters)
        return json_res

    @staticmethod
    def list_contracts_df(api_connection: ApiConnection, parameters: dict[str, Any]={}) -> Optional[pd.DataFrame]:
        """Lists contracts and displays in a dataframe

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param parameters: parameters to filter contracts
        :type parameters: str
        """
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contracts/embedded/', parameters)
        if json_res is not None and "results" in json_res:
        #json_res=ContractsApi.list_contracts(api_connection, parameters)
            df = pd.DataFrame(data=json_res['results'])
            return df
        return None

    @staticmethod
    def get_commodity_type_url(api_connection: ApiConnection, commodity_type_enum: ContractTypeEnum) -> str:
        """Fetches url for a commodity type from enum value

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param commodity_type_enum: type of commodity
        :type commodity_type_enum: str, required
        """

        return api_connection.get_base_url() + '/api/portfoliomanager/contractstatuses/' + str(parse_enum_type(commodity_type_enum)) + "/"

    @staticmethod
    def get_contract_url(api_connection: ApiConnection, contract_pk: int) -> str:
        """Fetches url for contracts from pk

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param contract_pk: personal key to a contract
        :type contract_pk: str, required
        """
        return api_connection.get_base_url() + '/api/portfoliomanager/contracts/' + str(contract_pk) + "/"

    @staticmethod
    def list_contract_statuses(api_connection: ApiConnection) ->  pd.DataFrame:
        """Lists the statuses of contracts

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        """
        logger.info("Fetching contract statuses")
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contractstatuses/')
        df = pd.DataFrame(data=json_res)
        return df

    @staticmethod
    def get_contract_status(api_connection: ApiConnection, enum: int) -> dict[str, Any]:
        """Gets contract status from enum

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param enum: id of contract status
        :type enum: str, required
        """
        logger.info("Fetching contract status " + str(enum))
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contractstatuses/' + str(enum) + "/")
        return json_res

    @staticmethod
    def get_contract_filters(api_connection: ApiConnection, parameters: dict[str, Any]={}) -> list[dict[str, Any]]:
        """Fetches contract filters

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param parameters: parameters to filter contract filters
        :type parameters: str
        """
        parameters_with_page_size = parameters | {'page_size' : '50'} if "page_size" not in parameters else parameters
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contractfilters/', parameters_with_page_size)
        return json_res

    @staticmethod
    def get_contract_filter_by_key(api_connection: ApiConnection, filter_pk: int):
        """Fetches contract filter from pk

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param filter_pk: key to contract filter
        :type filter_pk: str, required
        """
        logger.info("Loading contract filter with pk " + str(filter_pk))
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contractfilters/' + str(filter_pk) + "/")
        return json_res

    @staticmethod
    def list_contract_types(api_connection: ApiConnection) -> pd.DataFrame:
        """Lists the types of contracts

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        """
        logger.info("Fetching contract types")
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contracttypes/')
        df = pd.DataFrame(data=json_res)
        return df

    @staticmethod
    def list_commodity_types(api_connection: ApiConnection) -> pd.DataFrame:
        """Lists the types of commodities

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        """
        logger.info("Fetching commodity types")
        json_res = api_connection.exec_get_url('/api/markets/commoditytypes/')
        df = pd.DataFrame(data=json_res)
        return df

    @staticmethod
    def list_instrument_types(api_connection: ApiConnection) -> pd.DataFrame:
        """Lists the types of instruments

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        """
        logger.info("Fetching instrument types")
        json_res = api_connection.exec_get_url('/api/markets/instrumenttypes/')
        df = pd.DataFrame(data=json_res)
        return df

    @staticmethod
    def fetch_standard_contract(api_connection: ApiConnection, contract_pk: int) -> list[dict[str, Any]]:
        """Fetches standard contracts

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param contract_pk: personal key to a contract
        :type contract_pk: str, required
        """
        logger.info("Fetching full contract")
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contract-details/' + str(contract_pk) + "/")

        return json_res

    @staticmethod
    def fetch_bilateral_contract(api_connection: ApiConnection, contract_pk: int) -> dict[str, Any]:
        """Fetches bilateral contracts

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param contract_pk: personal key to a contract
        :type contract_pk: str, required
        """
        logger.info("Fetching full bilat contract")
        json_res = api_connection.exec_get_url('/api/portfoliomanager/contract-details/' + str(contract_pk) + "/")
        return json_res

    @staticmethod
    def generate_second_leg_contract(api_connection: ApiConnection, contract: Contract, external_tb: int) -> dict[str, Any]:
        """Generate a second leg contract for internal trades
        
        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param contract_dict: personal key to a contract
        :type contract_dict: str, required
        """
        logger.info("Generating second leg contract")
        contract_dict=contract.get_dict(api_connection)
        
        contract_dict['external_trading_book']= TradingBooksApi.get_tradingbook_url(api_connection, external_tb)
        try:
            logger.debug(api_connection.get_token())
        except Exception:
            logger.debug(api_connection, "No token")
        json_res = api_connection.exec_post_url('/api/portfoliomanager/contract-secondleg/', contract_dict)
        return json_res
    
    @staticmethod
    def generate_position_transfer_contract(api_connection: ApiConnection, contract: Contract, exchange: int) -> dict[str, Any]:
        """Generate a position transfer contract
        
        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param contract_dict: personal key to a contract
        :type contract_dict: str, required
        """
        logger.info("Generating position transfer contract")
        contract_dict=contract.get_dict(api_connection)
        try:
            logger.debug(api_connection.get_token())
        except Exception:
            logger.debug(api_connection, "No token")
        contract_dict['exchange']= exchange
        json_res = api_connection.exec_post_url('/api/portfoliomanager/transfer-position/', contract_dict)
        return json_res