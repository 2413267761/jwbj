import datetime
from flask import json
from flask_sqlalchemy import Pagination
from sqlalchemy.ext.declarative import DeclarativeMeta
import decimal

class APIEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime.datetime):
            return obj.strftime('%Y-%m-%d %H:%M:%S')
        elif isinstance(obj, datetime.date):
            return obj.strftime('%Y-%m-%d')
        elif isinstance(obj, datetime.time):
            return obj.isoformat()
        elif isinstance(obj, decimal.Decimal):
            return float(obj)
        elif hasattr(obj, 'to_dict'):
            return self.default(obj.to_dict())
        elif isinstance(obj.__class__, DeclarativeMeta):
            return self.default({i.name: getattr(obj, i.name) for i in obj.__table__.columns})
        elif isinstance(obj, dict):
            for k in obj:
                try:
                    if isinstance(obj[k], (datetime.datetime, datetime.date, DeclarativeMeta)):
                        obj[k] = self.default(obj[k])
                    else:
                        obj[k] = obj[k]
                except TypeError:
                    obj[k] = None
            return obj
        elif isinstance(obj, Pagination):
            data = {'total': obj.total,'rows': obj.items, 'code':0, 'msg': ''}
            return self.default(data)
        return json.JSONEncoder.default(self, obj)
 