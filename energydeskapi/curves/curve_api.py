import logging
from typing import Optional
from urllib.parse import urlencode

import pandas as pd
import json
import ast

import pendulum

from energydeskapi.sdk.api_connection import ApiConnection, IApiConnection
from energydeskapi.sdk.common_utils import not_nones_in_dict_values, optional_map

from energydeskapi.types.market_enum_types import MarketEnum, BlockSizeEnum
from energydeskapi.types.common_enum_types import PeriodResolutionEnum
from energydeskapi.sdk.pandas_utils import convert_dataframe_to_localtime
logger = logging.getLogger(__name__)

class CurveApi:
    """Class for price curves

    """

    @staticmethod
    def get_curve_models(api_connection: ApiConnection):
        """Lists the types of commodities

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        """
        logger.info("Fetching curve models")
        json_res = api_connection.exec_get_url('/api/curvemanager/forwardcurvemodels/')
        return json_res
    @staticmethod
    def get_curve_models_df(api_connection: ApiConnection):
        """Lists the types of commodities

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        """
        logger.info("Fetching curve models")
        json_res = api_connection.exec_get_url('/api/curvemanager/forwardcurvemodels/')
        df = pd.DataFrame(data=json_res)
        return df

    @staticmethod
    def generate_forward_curve(api_connection ,period_from, period_until, price_area, currency_code, curve_model_key,
                               param_int_1=None,param_int_2=None,param_int_3=None,param_int_4=None,
                               param_str_1=None,param_str_2=None):
        """Fetches hourly price curve

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        :param from_period: period from
        :type from_period: str, required
        :param until_period: period to
        :type until_period: str, required
        :param price_area: price area
        :type price_area: str, required
        :param currency_code: specified currency (NOK, EUR, etc.)
        :type currency_code: str, required
        """
        logger.info("Fetching forward curve")
        qry_payload = {
            "price_area": price_area,
            "currency_code": currency_code,
            "period_from": period_from,
            "period_until": period_until,
            "curve_model_key":curve_model_key,
        }
        if param_int_1 is not None:
            qry_payload['param_int_1']= param_int_1
        if param_int_2 is not None:
            qry_payload['param_int_2']= param_int_2
        if param_int_3 is not None:
            qry_payload['param_int_3']= param_int_3
        if param_int_4 is not None:
            qry_payload['param_int_4']= param_int_4
        if param_str_1 is not None:
            qry_payload['param_str_1']= param_str_1
        if param_str_2 is not None:
            qry_payload['param_str_2']= param_str_2
        if logger.isEnabledFor(logging.DEBUG):
            logger.debug(f"Forward curve query payload {qry_payload}")
        success, json_res, status_code, error_msg = api_connection.exec_post_url('/api/curvemanager/generate-forwardcurve/', qry_payload)
        return success, json_res, status_code, error_msg

    @staticmethod
    def generate_forward_curve_df(api_connection ,period_from, period_until, price_area, currency_code, curve_model_key,
                               param_int_1=None,param_int_2=None,param_int_3=None,param_int_4=None,
                               param_str_1=None,param_str_2=None):
        success, json_res, status_code, error_msg=CurveApi.generate_forward_curve(api_connection,
                    period_from, period_until, price_area, currency_code, curve_model_key,
                    param_int_1,param_int_2,param_int_3,param_int_4, param_str_1,param_str_2)
        if json_res is not None:
            df = pd.DataFrame(data=eval(json_res))
            return success, df, status_code, error_msg
        return success, None, status_code, error_msg

    @staticmethod
    def get_curves_on_date(api_connection: ApiConnection ,price_date: str):
        logger.info("Fetching curves")
        json_res = api_connection.exec_get_url('/api/curvemanager/listcurves/', {'price_date':price_date})
        return json_res

    @staticmethod
    def upload_forward_curve(api_connection: ApiConnection ,price_date: str, price_area: str,
                                currency_code: str, forward_curve_model: int,
                                period_prices: list[dict],
                                period_resolution: str=PeriodResolutionEnum.HOURLY.value,
                                market_name: str=MarketEnum.NORDIC_POWER.name,
                                convert_to_other_currencies:bool=False
                             ):

        payload={
            'market_name': market_name,
            'price_date': price_date,
            'price_area':price_area,
            'forward_curve_model': forward_curve_model,
            'period_resolution':period_resolution,
            'currency_code':currency_code,
            'periods':period_prices, #period_prices_df.to_json(orient='records',date_format='iso')
            'convert_to_other_currencies':convert_to_other_currencies
        }
        print(payload)
        success, json_res, status_code, error_msg = api_connection.exec_post_url('/api/curvemanager/upload-forwardcurve/', payload)
        return success, json_res, status_code, error_msg

    @staticmethod
    def get_latest_forward_curve(api_connection: ApiConnection, parameters: dict={}):
        """Fetches all companies

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        """
        json_res=api_connection.exec_get_url('/api/curvemanager/forwardcurves/latest/', parameters)
        if json_res is None:
            return None
        return json_res

    @staticmethod
    def get_available_areas(api_connection: ApiConnection, parameters: dict={}):
        """Fetches all companies

        :param api_connection: class with API token for use with API
        :type api_connection: str, required
        """
        json_res=api_connection.exec_get_url('/api/curvemanager/forwardcurves/availableareas/', parameters)
        if json_res is None:
            return None
        return json_res

    @staticmethod
    def retrieve_rolling_products(api_connection , price_area, days_back=40):
        json_res=api_connection.exec_get_url('/api/curvemanager/getrollingproducts/', {"price_area":price_area, 'daysback':days_back})
        if json_res is None:
            return None
        #js=eval(json_res)
        if type(json_res)==str:
            json_res=json.loads(json_res)
        df = pd.DataFrame(data=json_res)
        return df

    @staticmethod
    def retrieve_latest_forward_curve(api_connection , price_area,
                                currency_code, forward_curve_model,
                                period_resolution=PeriodResolutionEnum.DAILY.value,
                               market_name=MarketEnum.NORDIC_POWER.name, cutoff_date=None):

        payload={
            'market_name': market_name,
            'price_area':price_area,
            "period_resolution":period_resolution,
            'forward_curve_model': forward_curve_model,
            'currency_code':currency_code,
        }
        if cutoff_date is not None:
            payload['price_date']=str(cutoff_date)
        success, json_res, status_code, error_msg = api_connection.exec_post_url('/api/curvemanager/retrieve-forwardcurve/', payload)
        return success, json_res, status_code, error_msg


    @staticmethod
    def get_spotforward_curve(api_connection , price_area,
                                currency_code, forward_curve_model="PRICEIT",
                                period_resolution=PeriodResolutionEnum.DAILY.value,
                                market_name=MarketEnum.NORDIC_POWER.name):
        payload={}
        if market_name is not None:
            payload['market_name']=market_name
        if price_area is not None:
            payload['price_area']=price_area
        if period_resolution is not None:
            payload['period_resolution']=period_resolution
        if forward_curve_model is not None:
            payload['forward_curve_model']=forward_curve_model
        if currency_code is not None:
            payload['currency_code']=currency_code

        success, json_res, status_code, error_msg = api_connection.exec_post_url('/api/curvemanager/spotforwardcurve/', payload)
        return success, json_res, status_code, error_msg


    @staticmethod
    def retrieve_latest_forward_curve_df(api_connection , price_area,
                                currency_code, forward_curve_model,
                                period_resolution=PeriodResolutionEnum.DAILY.value,
                               market_name=MarketEnum.NORDIC_POWER.name, cutoff_date=None):


        success, json_res, status_code, error_msg = CurveApi.retrieve_latest_forward_curve(api_connection, price_area,
                                currency_code, forward_curve_model,period_resolution,market_name,cutoff_date=cutoff_date)
        if success:
            if logger.isEnabledFor(logging.DEBUG):
                logger.debug(f"latest forward curve data: {json_res}")
            df = pd.DataFrame(data=eval(json_res))
            df.index = df['period_from']
            df=convert_dataframe_to_localtime(df)
            return success, df, status_code, error_msg
        else:
            return success, None, status_code, error_msg

    @staticmethod
    def get_spotforward_curve_df(api_connection: IApiConnection , price_area: str,
                                currency_code: str, forward_curve_model: str ="PRICEIT",
                                period_resolution: str=PeriodResolutionEnum.DAILY.value,
                                market_name: str=MarketEnum.NORDIC_POWER.name):
        success, json_res, status_code, error_msg = CurveApi.retrieve_latest_forward_curve(api_connection, price_area,
                                currency_code, forward_curve_model,period_resolution,market_name)
        if success:
            df = pd.DataFrame(data=eval(json_res))
            df.index = df['period_from']
            df.index = pd.to_datetime(df.index)
            df['period_from'] = pd.to_datetime(df['period_from'])
            df['period_until'] = pd.to_datetime(df['period_until'])
            df = df.tz_convert("Europe/Oslo")
            df['date'] = df['period_from'].dt.date

            #df=convert_dataframe_to_localtime(df)
            return success, df, status_code, error_msg
        else:
            return success, None, status_code, error_msg

    @staticmethod
    def build_smooth_curve(api_connection: IApiConnection,
                           days: int, start_date: pendulum.Date, use_closing_prices: bool, store_curve: bool,
                           min_ask_bid_spread: Optional[float], overlapping_from_blocksize: Optional[BlockSizeEnum], blocksizes_excluded: Optional[list[BlockSizeEnum]],
                           tickers_excluded: Optional[list[str]], specific_curves: Optional[list[str]],
                           additional_years_number: Optional[int] = None, increase_per_year: Optional[float] = None):
        qry_params = not_nones_in_dict_values({
            "days": days,
            "start_date": start_date.isoformat(),
            "use_closing_prices": str(use_closing_prices).lower(),
            "store_curve": str(store_curve).lower(),
            "min_ask_bid_spread": min_ask_bid_spread,
            "overlapping_from_blocksize": optional_map(overlapping_from_blocksize, lambda b: b.name),
            "blocksizes_excluded": [b.name for b in blocksizes_excluded] if blocksizes_excluded is not None else None,
            "tickers_excluded": tickers_excluded,
            "specific_curves": specific_curves,
            "additional_years_number": additional_years_number,
            # increase_per_year applies only to the additional years
            "increase_per_year": increase_per_year if additional_years_number is not None else None,
        })
        url = f'/api/curvemanager/build-smooth-curve/?{urlencode(qry_params, doseq=True)}'
        logger.info(f"Build smooth curve with url {url}")
        success, json_res, status_code, error_msg = api_connection.exec_post_url(url, {}, do_not_add_trailing_slash=True)
        return success, json_res, status_code, error_msg

    @staticmethod
    def build_smooth_curve_db_params(api_connection: IApiConnection,
                           days: int, start_date: pendulum.Date, store_curve: bool):
        qry_params = not_nones_in_dict_values({
            "days": days,
            "start_date": start_date.isoformat(),
            "store_curve": str(store_curve).lower(),
        })
        url = f'/api/curvemanager/build-smooth-curve-db-params/?{urlencode(qry_params, doseq=True)}'
        logger.info(f"Build smooth curve db params with url {url}")
        success, json_res, status_code, error_msg = api_connection.exec_post_url(url, {}, do_not_add_trailing_slash=True)
        return success, json_res, status_code, error_msg