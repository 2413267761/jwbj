from flask import Blueprint, abort, render_template

from .. import main as main_bp
from app.util import build_template_path

bp = Blueprint('games', __name__)
main_bp.register_blueprint(bp, url_prefix='/games')

TPL = '/games/'

GAMES = [
    {'slug': '2048', 'name': '2048', 'icon': 'fa-th', 'desc': '滑动合并数字，挑战 2048 方块'},
    {'slug': 'snake', 'name': '贪吃蛇', 'icon': 'fa-gamepad', 'desc': '经典贪吃蛇，轻松上手'},
    {'slug': 'memory', 'name': '记忆翻牌', 'icon': 'fa-clone', 'desc': '12 张牌配对，锻炼记忆力'},
    {'slug': 'whack', 'name': '打地鼠', 'icon': 'fa-hand-pointer-o', 'desc': '60 秒内尽可能多地击中地鼠'},
    {'slug': 'breakout', 'name': '打砖块', 'icon': 'fa-cube', 'desc': '移动挡板反弹小球，消除砖块'},
    {'slug': 'pvz', 'name': '植物大战僵尸', 'icon': 'fa-leaf', 'desc': '种植植物，抵御僵尸进攻'},
    {'slug': 'life', 'name': '人生模拟器', 'icon': 'fa-user-circle', 'desc': '随机天赋开局，体验别样人生'},
    {'slug': 'mines', 'name': '扫雷', 'icon': 'fa-bomb', 'desc': '翻开格子，避开地雷'},
    {'slug': 'gomoku', 'name': '五子棋', 'icon': 'fa-circle-o', 'desc': '黑白对弈，先连五子者胜'},
    {'slug': 'tetris', 'name': '俄罗斯方块', 'icon': 'fa-th-large', 'desc': '旋转方块，消除满行'},
    {'slug': 'flappy', 'name': '飞扬小鸟', 'icon': 'fa-twitter', 'desc': '点击飞跃，穿越管道'},
    {'slug': 'reaction', 'name': '反应测试', 'icon': 'fa-bolt', 'desc': '测试你的反应速度'},
    {'slug': 'guess', 'name': '猜数字', 'icon': 'fa-question-circle', 'desc': '1～100 之间猜中秘密数字'},
    {'slug': 'puzzle15', 'name': '数字华容道', 'icon': 'fa-sort-numeric-asc', 'desc': '滑动方块，按顺序排列'},
    {'slug': 'plane', 'name': '飞机大战', 'icon': 'fa-fighter-jet', 'desc': '击落敌机，尽可能高分'},
    {'slug': 'tic', 'name': '井字棋', 'icon': 'fa-times', 'desc': '与电脑对战三子连珠'},
    {'slug': 'rps', 'name': '石头剪刀布', 'icon': 'fa-hand-rock-o', 'desc': '经典猜拳，连胜挑战'},
]


@bp.get('/')
def index():
    return render_template(build_template_path(TPL + 'index.html'), games=GAMES)


@bp.get('/<slug>/')
def play(slug):
    game = next((g for g in GAMES if g['slug'] == slug), None)
    if not game:
        abort(404)
    return render_template(
        build_template_path(TPL + f'{slug}.html'),
        game=game,
        games=GAMES,
    )
