"""站内通知模块测试"""
import unittest

from app import create_app
from app.ext import db
from app.model.extras import UserNotification
from app.util.notify import notify_if, notify_user
from app.util.schema_sync import sync_feature_schema


class NotifyTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing', app_mode='blog')
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        sync_feature_schema()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_notify_user_creates_record(self):
        notify_user(1, '标题', '内容', '/link')
        db.session.commit()
        row = UserNotification.query.first()
        self.assertIsNotNone(row)
        self.assertEqual(row.user_id, 1)
        self.assertEqual(row.title, '标题')
        self.assertEqual(row.content, '内容')
        self.assertEqual(row.link, '/link')

    def test_notify_if_skips_self(self):
        notify_if(5, '标题', '内容', actor_id=5)
        db.session.commit()
        self.assertEqual(UserNotification.query.count(), 0)

    def test_notify_if_notifies_other(self):
        notify_if(5, '标题', '内容', actor_id=3)
        db.session.commit()
        self.assertEqual(UserNotification.query.count(), 1)


if __name__ == '__main__':
    unittest.main()
