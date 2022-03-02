git clone https://gitee.com/pojoin/h3blog.git
cd h3blog
python -m venv venv
source venv/bin/activate 
pip install -r requirements.txt
export FLASK_ENV=development
echo 您已经成功安装了h3blog，即将自动启动。
flask run
reboot