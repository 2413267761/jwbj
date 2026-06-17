"""前台关键路由测试"""
import unittest

from app import create_app
from app.ext import db
from app.model import Article, Category, User
from app.util.schema_sync import sync_feature_schema
from datetime import datetime


class RouteTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app.config['H3BLOG_COMMENT'] = True
        self.app.config['H3BLOG_COMMENT_MODERATE'] = False
        self.app.config['H3BLOG_TEMPLATE'] = 'tend'
        self.app.config['CACHE_OPTIONS'] = {}
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        sync_feature_schema()
        self._seed()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def _seed(self):
        cat = Category(title='测试', name='test', order_num=1, visible=1)
        db.session.add(cat)
        db.session.flush()
        article = Article(
            title='测试文章',
            name='test-article',
            content='# hello\n\n## section\n\nworld',
            content_html='<h1>hello</h1><h2>section</h2><p>world</p>',
            summary='摘要',
            toc='<ul><li><a href="#section">section</a></li></ul>',
            state=1,
            publish_time=datetime(2025, 10, 26, 12, 0),
            category_id=cat.id,
            ai_summary='AI一句话摘要',
        )
        db.session.add(article)
        user = User(username='tester', email='t@example.com', password='123456', user_type='member')
        db.session.add(user)
        db.session.commit()

    def test_health(self):
        r = self.client.get('/health')
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data['status'], 'ok')

    def test_archives(self):
        r = self.client.get('/archives/')
        self.assertEqual(r.status_code, 200)
        self.assertIn('文章归档', r.get_data(as_text=True))

    def test_article_detail(self):
        r = self.client.get('/article/test-article/')
        self.assertEqual(r.status_code, 200)
        text = r.get_data(as_text=True)
        self.assertIn('测试文章', text)
        self.assertIn('目录', text)
        self.assertIn('hello', text)

    def test_rss(self):
        r = self.client.get('/feed.xml')
        self.assertEqual(r.status_code, 200)
        self.assertIn('测试文章', r.get_data(as_text=True))

    def test_rss_page(self):
        r = self.client.get('/rss/')
        self.assertEqual(r.status_code, 200)
        self.assertIn('RSS 订阅', r.get_data(as_text=True))

    def test_favorite_status(self):
        r = self.client.get('/article/1/favorite/status/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()['code'], 1)


if __name__ == '__main__':
    unittest.main()
