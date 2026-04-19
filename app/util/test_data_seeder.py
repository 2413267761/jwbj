"""
测试数据生成脚本
用于生成测试分类、标签和文章数据，以便测试删除保护功能
"""
from datetime import datetime
from app.ext import db
from app.model import Category, Tag, Article


def create_test_data():
    """
    创建测试数据
    - 分类：3个（2个有文章，1个空分类）
    - 标签：4个（2个有文章，2个空标签）
    - 文章：5篇（关联不同的分类和标签）
    """
    
    print("开始创建测试数据...")
    
    parent_category = Category(
        title='技术博客',
        name='tech_blog',
        desp='技术博客主分类',
        order_num=1,
        visible=1
    )
    db.session.add(parent_category)
    db.session.flush()
    
    category1 = Category(
        title='Python教程',
        name='python_tutorial',
        parent_id=parent_category.id,
        desp='Python相关教程文章',
        order_num=1,
        visible=1
    )
    db.session.add(category1)
    
    category2 = Category(
        title='Flask框架',
        name='flask_framework',
        parent_id=parent_category.id,
        desp='Flask框架相关文章',
        order_num=2,
        visible=1
    )
    db.session.add(category2)
    
    category3 = Category(
        title='空分类',
        name='empty_category',
        parent_id=parent_category.id,
        desp='这个分类没有文章，可以测试删除功能',
        order_num=3,
        visible=1
    )
    db.session.add(category3)
    
    db.session.flush()
    
    tag1 = Tag(name='Python基础', code='python_basic', visible=1)
    tag2 = Tag(name='Flask入门', code='flask_intro', visible=1)
    tag3 = Tag(name='Web开发', code='web_dev', visible=1)
    tag4 = Tag(name='空标签', code='empty_tag', visible=1)
    
    db.session.add_all([tag1, tag2, tag3, tag4])
    db.session.flush()
    
    article1 = Article(
        title='Python 列表推导式详解',
        name='python-list-comprehension',
        editor='markdown',
        content='# Python 列表推导式\n\n列表推导式是Python中一种简洁的创建列表的方式。',
        summary='本文详细介绍Python列表推导式的用法',
        state=1,
        publish_time=datetime.now(),
        author='admin',
        category_id=category1.id
    )
    article1.tags.append(tag1)
    article1.tags.append(tag3)
    db.session.add(article1)
    
    article2 = Article(
        title='Python 装饰器入门教程',
        name='python-decorator-tutorial',
        editor='markdown',
        content='# Python 装饰器\n\n装饰器是Python中一种高级特性。',
        summary='本文介绍Python装饰器的基本概念和使用方法',
        state=1,
        publish_time=datetime.now(),
        author='admin',
        category_id=category1.id
    )
    article2.tags.append(tag1)
    db.session.add(article2)
    
    article3 = Article(
        title='Flask 路由系统详解',
        name='flask-routing-guide',
        editor='markdown',
        content='# Flask 路由\n\nFlask的路由系统非常灵活。',
        summary='本文详细介绍Flask框架的路由系统',
        state=1,
        publish_time=datetime.now(),
        author='admin',
        category_id=category2.id
    )
    article3.tags.append(tag2)
    article3.tags.append(tag3)
    db.session.add(article3)
    
    article4 = Article(
        title='Flask 模板引擎 Jinja2',
        name='flask-jinja2-template',
        editor='markdown',
        content='# Jinja2 模板\n\nJinja2是Flask默认使用的模板引擎。',
        summary='本文介绍Flask中Jinja2模板引擎的使用',
        state=1,
        publish_time=datetime.now(),
        author='admin',
        category_id=category2.id
    )
    article4.tags.append(tag2)
    db.session.add(article4)
    
    article5 = Article(
        title='Flask 请求和响应',
        name='flask-request-response',
        editor='markdown',
        content='# Flask 请求处理\n\nFlask使用request对象处理请求。',
        summary='本文介绍Flask中请求和响应的处理方式',
        state=1,
        publish_time=datetime.now(),
        author='admin',
        category_id=category2.id
    )
    article5.tags.append(tag2)
    article5.tags.append(tag3)
    db.session.add(article5)
    
    db.session.commit()
    
    print("\n测试数据创建完成！")
    print("\n=== 分类数据 ===")
    print(f"1. 技术博客 (父分类)")
    print(f"   ├── Python教程 - 关联 {category1.articles_count()} 篇文章")
    print(f"   ├── Flask框架 - 关联 {category2.articles_count()} 篇文章")
    print(f"   └── 空分类 - 关联 {category3.articles_count()} 篇文章 (可测试删除)")
    
    print("\n=== 标签数据 ===")
    print(f"1. Python基础 - 关联 {tag1.articles.count()} 篇文章")
    print(f"2. Flask入门 - 关联 {tag2.articles.count()} 篇文章")
    print(f"3. Web开发 - 关联 {tag3.articles.count()} 篇文章")
    print(f"4. 空标签 - 关联 {tag4.articles.count()} 篇文章 (可测试删除)")
    
    print("\n=== 文章数据 ===")
    print(f"共创建 5 篇测试文章")
    print("- Python教程分类: 2篇")
    print("- Flask框架分类: 3篇")
    
    print("\n=== 测试建议 ===")
    print("1. 尝试删除 'Python教程' 分类 - 应该失败，因为有2篇文章关联")
    print("2. 尝试删除 'Flask入门' 标签 - 应该失败，因为有3篇文章关联")
    print("3. 尝试删除 '空分类' - 应该成功，因为没有文章关联")
    print("4. 尝试删除 '空标签' - 应该成功，因为没有文章关联")
    
    return {
        'categories': [parent_category, category1, category2, category3],
        'tags': [tag1, tag2, tag3, tag4],
        'articles': [article1, article2, article3, article4, article5]
    }


def cleanup_test_data():
    """
    清理测试数据
    """
    print("开始清理测试数据...")
    
    Article.query.filter(Article.title.like('%Python%')).delete(synchronize_session=False)
    Article.query.filter(Article.title.like('%Flask%')).delete(synchronize_session=False)
    
    Tag.query.filter(Tag.name.in_(['Python基础', 'Flask入门', 'Web开发', '空标签'])).delete(synchronize_session=False)
    
    Category.query.filter(Category.name.in_(['tech_blog', 'python_tutorial', 'flask_framework', 'empty_category'])).delete(synchronize_session=False)
    
    db.session.commit()
    print("测试数据清理完成！")


if __name__ == '__main__':
    import sys
    import os
    
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    
    from app import create_app
    
    app = create_app()
    with app.app_context():
        if len(sys.argv) > 1 and sys.argv[1] == 'cleanup':
            cleanup_test_data()
        else:
            create_test_data()
