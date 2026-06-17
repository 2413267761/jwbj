"""站内通知 API 测试"""
import unittest

from app import create_app
from app.ext import db
from app.model import Member
from app.model.extras import UserNotification
from app.util.notify import notify_user
from app.util.schema_sync import sync_feature_schema


class NotificationApiTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing', app_mode='blog')
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        sync_feature_schema()
        self.member = Member(username='notify_user', email='n@example.com', password='123456')
        db.session.add(self.member)
        db.session.commit()
        notify_user(self.member.id, '测试通知', '你好', '/')
        db.session.commit()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def _login(self):
        with self.client.session_transaction() as sess:
            sess['_user_id'] = f'member.{self.member.id}'
            sess['_fresh'] = True

    def test_notifications_requires_login(self):
        r = self.client.get('/notifications/')
        self.assertIn(r.status_code, (302, 401))

    def test_notifications_list(self):
        self._login()
        r = self.client.get('/notifications/')
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data['code'], 1)
        self.assertEqual(data['unread'], 1)
        self.assertEqual(len(data['items']), 1)
        self.assertEqual(data['items'][0]['title'], '测试通知')

    def test_notifications_mark_read(self):
        self._login()
        r = self.client.post('/notifications/read/', json={})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()['code'], 1)
        unread = UserNotification.query.filter_by(user_id=self.member.id, is_read=0).count()
        self.assertEqual(unread, 0)


if __name__ == '__main__':
    unittest.main()
