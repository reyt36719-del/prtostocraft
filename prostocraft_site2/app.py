from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
import os
import datetime
import random
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

# Создание базы данных
def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    table_exists = c.fetchone()
    
    if not table_exists:
        c.execute('''CREATE TABLE users (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     username TEXT UNIQUE NOT NULL,
                     password TEXT NOT NULL,
                     email TEXT,
                     balance INTEGER DEFAULT 0,
                     privileges TEXT DEFAULT '')''')
        
        c.execute('''CREATE TABLE purchases (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     user_id INTEGER,
                     privilege_name TEXT,
                     price INTEGER,
                     purchase_date TEXT,
                     status TEXT DEFAULT 'active',
                     FOREIGN KEY (user_id) REFERENCES users (id))''')
        
        c.execute('''CREATE TABLE transactions (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     user_id INTEGER,
                     amount INTEGER,
                     method TEXT,
                     date TEXT,
                     status TEXT DEFAULT 'completed',
                     FOREIGN KEY (user_id) REFERENCES users (id))''')
        
        admin_password = generate_password_hash('admin')
        c.execute('''INSERT INTO users (username, password, email) 
                     VALUES (?, ?, ?)''', ('admin', admin_password, 'admin@prostocraft.ru'))
    else:
        c.execute("PRAGMA table_info(users)")
        columns = [col[1] for col in c.fetchall()]
        
        if 'balance' not in columns:
            c.execute('ALTER TABLE users ADD COLUMN balance INTEGER DEFAULT 0')
        if 'privileges' not in columns:
            c.execute('ALTER TABLE users ADD COLUMN privileges TEXT DEFAULT ""')
        
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='purchases'")
        if not c.fetchone():
            c.execute('''CREATE TABLE purchases (
                         id INTEGER PRIMARY KEY AUTOINCREMENT,
                         user_id INTEGER,
                         privilege_name TEXT,
                         price INTEGER,
                         purchase_date TEXT,
                         status TEXT DEFAULT 'active',
                         FOREIGN KEY (user_id) REFERENCES users (id))''')
        
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='transactions'")
        if not c.fetchone():
            c.execute('''CREATE TABLE transactions (
                         id INTEGER PRIMARY KEY AUTOINCREMENT,
                         user_id INTEGER,
                         amount INTEGER,
                         method TEXT,
                         date TEXT,
                         status TEXT DEFAULT 'completed',
                         FOREIGN KEY (user_id) REFERENCES users (id))''')
    
    conn.commit()
    conn.close()

# Данные о сервере
SERVER_INFO = {
    'name': 'ProstoCraft',
    'ip': 'mc.prostocraft.ru',
    'version': '1.20.1',
    'online_players': 42,
    'max_players': 100,
    'description': 'Лучший ванильный сервер с дружным комьюнити!'
}

@app.route('/')
def index():
    return render_template('index.html', server=SERVER_INFO, user=session.get('user'))

@app.route('/servers')
def servers():
    servers_list = [
        {'name': 'ProstoCraft Main', 'ip': 'mc.prostocraft.ru', 'online': 42, 'max': 100, 'version': '1.20.1'},
        {'name': 'ProstoCraft MiniGames', 'ip': 'minigames.prostocraft.ru', 'online': 28, 'max': 50, 'version': '1.20.1'},
        {'name': 'ProstoCraft Hardcore', 'ip': 'hardcore.prostocraft.ru', 'online': 15, 'max': 30, 'version': '1.20.1'}
    ]
    return render_template('servers.html', servers=servers_list, user=session.get('user'))

@app.route('/rules')
def rules():
    return render_template('rules.html', server=SERVER_INFO, user=session.get('user'))

@app.route('/privileges')
def privileges():
    privileges_list = [
        {
            'name': 'VIP',
            'price': 299,
            'price_text': '299₽',
            'color': '#48bb78',
            'features': [
                '🎮 Доступ к VIP-зоне спавна',
                '💼 3 дополнительных слота в эндерсундуке',
                '⚡ Приоритет в подключении к серверу',
                '🎨 Возможность использовать цветные ники',
                '🎁 Ежемесячный VIP-набор'
            ]
        },
        {
            'name': 'PREMIUM',
            'price': 699,
            'price_text': '699₽',
            'color': '#667eea',
            'features': [
                '✅ Все преимущества VIP',
                '🏠 2 дополнительных варпа на приват',
                '🔧 Доступ к команде /fly (полет)',
                '⚔️ Увеличенный урон на 10%',
                '💎 Эксклюзивный доступ к Premium-ресурсам'
            ]
        },
        {
            'name': 'LEGEND',
            'price': 1499,
            'price_text': '1499₽',
            'color': '#ed8936',
            'features': [
                '⭐ Все преимущества Premium',
                '👑 Уникальный префикс Legend в чате',
                '🏰 Возможность создавать до 10 варпов',
                '🎯 Доступ к команде /nightvision',
                '💼 10 слотов в эндерсундуке'
            ]
        },
        {
            'name': 'CREATOR',
            'price': 2999,
            'price_text': '2999₽',
            'color': '#9f7aea',
            'features': [
                '🚀 Все преимущества Legend',
                '🎬 Специальная роль в Discord',
                '🔓 Доступ к творческому режиму',
                '🌟 Возможность создавать свои ивенты',
                '💡 Персональная поддержка от администрации'
            ]
        }
    ]
    return render_template('privileges.html', 
                         privileges=privileges_list, 
                         user=session.get('user'),
                         server=SERVER_INFO)

@app.route('/buy/<priv_name>', methods=['GET', 'POST'])
def buy_privilege(priv_name):
    if 'user' not in session:
        flash('Для покупки привилегии необходимо войти в систему', 'warning')
        return redirect(url_for('login'))
    
    privileges = {
        'vip': {'name': 'VIP', 'price': 299},
        'premium': {'name': 'PREMIUM', 'price': 699},
        'legend': {'name': 'LEGEND', 'price': 1499},
        'creator': {'name': 'CREATOR', 'price': 2999}
    }
    
    if priv_name.lower() not in privileges:
        flash('Привилегия не найдена', 'error')
        return redirect(url_for('privileges'))
    
    priv = privileges[priv_name.lower()]
    
    if request.method == 'POST':
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        c.execute('SELECT id, balance FROM users WHERE username = ?', (session['user'],))
        user_data = c.fetchone()
        
        if not user_data:
            flash('Пользователь не найден', 'error')
            conn.close()
            return redirect(url_for('login'))
            
        user_id, balance = user_data
        
        if balance >= priv['price']:
            new_balance = balance - priv['price']
            c.execute('UPDATE users SET balance = ? WHERE id = ?', (new_balance, user_id))
            
            c.execute('''INSERT INTO purchases (user_id, privilege_name, price, purchase_date) 
                         VALUES (?, ?, ?, ?)''', 
                     (user_id, priv['name'], priv['price'], datetime.datetime.now().isoformat()))
            
            c.execute('SELECT privileges FROM users WHERE id = ?', (user_id,))
            result = c.fetchone()
            current_privs = result[0] if result else ''
            new_privs = current_privs + priv['name'] + ',' if current_privs else priv['name'] + ','
            c.execute('UPDATE users SET privileges = ? WHERE id = ?', (new_privs, user_id))
            
            conn.commit()
            conn.close()
            
            flash(f'🎉 Поздравляем! Вы приобрели привилегию {priv["name"]}!', 'success')
            return redirect(url_for('profile'))
        else:
            flash(f'❌ Недостаточно средств! Вам не хватает {priv["price"] - balance} ₽', 'error')
            conn.close()
            return redirect(url_for('buy_privilege', priv_name=priv_name))
    
    return render_template('buy_privilege.html', 
                         priv=priv,
                         user=session.get('user'),
                         server=SERVER_INFO)

@app.route('/profile')
def profile():
    if 'user' not in session:
        flash('Для просмотра профиля необходимо войти в систему', 'warning')
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT id, username, email, balance, privileges FROM users WHERE username = ?', (session['user'],))
    user_data = c.fetchone()
    
    if user_data:
        user_id, username, email, balance, privileges_str = user_data
        
        c.execute('SELECT privilege_name, price, purchase_date FROM purchases WHERE user_id = ? ORDER BY id DESC', (user_id,))
        purchases = c.fetchall()
        
        c.execute('SELECT amount, method, date FROM transactions WHERE user_id = ? ORDER BY id DESC LIMIT 5', (user_id,))
        transactions = c.fetchall()
        
        user_privileges = [p.strip() for p in (privileges_str or '').split(',') if p.strip()]
    else:
        purchases = []
        transactions = []
        user_privileges = []
        username = session['user']
        email = ''
        balance = 0
    
    conn.close()
    
    return render_template('profile.html', 
                         username=username,
                         email=email,
                         balance=balance,
                         privileges=user_privileges,
                         purchases=purchases,
                         transactions=transactions,
                         user=session.get('user'),
                         server=SERVER_INFO)

@app.route('/deposit')
def deposit():
    if 'user' not in session:
        flash('Для пополнения баланса необходимо войти в систему', 'warning')
        return redirect(url_for('login'))
    
    return render_template('deposit.html', 
                         balance=0,
                         user=session.get('user'),
                         server=SERVER_INFO)

@app.route('/deposit/process', methods=['POST'])
def deposit_process():
    if 'user' not in session:
        return jsonify({'error': 'Не авторизован'}), 401
    
    amount = int(request.form.get('amount', 0))
    method = request.form.get('method', 'card')
    
    if amount <= 0:
        return jsonify({'error': 'Неверная сумма'}), 400
    
    if amount > 10000:
        return jsonify({'error': 'Максимальная сумма пополнения 10 000 ₽'}), 400
    
    payment_id = ''.join([str(random.randint(0, 9)) for _ in range(10)])
    
    import time
    time.sleep(1.5)
    
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT id FROM users WHERE username = ?', (session['user'],))
    user_id = c.fetchone()[0]
    
    c.execute('UPDATE users SET balance = balance + ? WHERE id = ?', (amount, user_id))
    
    c.execute('''INSERT INTO transactions (user_id, amount, method, date) 
                 VALUES (?, ?, ?, ?)''', 
              (user_id, amount, method, datetime.datetime.now().isoformat()))
    
    conn.commit()
    conn.close()
    
    return jsonify({
        'success': True,
        'payment_id': payment_id,
        'amount': amount,
        'method': method
    })

@app.route('/get_balance')
def get_balance():
    if 'user' not in session:
        return jsonify({'balance': 0})
    
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT balance FROM users WHERE username = ?', (session['user'],))
    result = c.fetchone()
    conn.close()
    
    return jsonify({'balance': result[0] if result else 0})

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        c.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = c.fetchone()
        conn.close()
        
        if user and check_password_hash(user[2], password):
            session['user'] = username
            flash('Успешный вход в систему!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Неверное имя пользователя или пароль', 'error')
    
    return render_template('login.html', user=session.get('user'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form.get('email', '')
        
        hashed_password = generate_password_hash(password)
        
        try:
            conn = sqlite3.connect('users.db')
            c = conn.cursor()
            c.execute('INSERT INTO users (username, password, email) VALUES (?, ?, ?)',
                     (username, hashed_password, email))
            conn.commit()
            conn.close()
            
            flash('Регистрация успешна! Теперь вы можете войти.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Имя пользователя уже занято', 'error')
    
    return render_template('register.html', user=session.get('user'))

@app.route('/logout')
def logout():
    session.pop('user', None)
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('index'))

@app.route('/connect_main')
def connect_main():
    if 'user' in session:
        flash(f'Подключение к основному серверу {SERVER_INFO["ip"]}', 'success')
    else:
        flash('Для подключения к серверу необходимо войти в систему', 'warning')
    return redirect(url_for('index'))

@app.route('/donate')
def donate():
    flash('Переход на страницу доната...', 'info')
    return redirect(url_for('deposit'))

if __name__ == '__main__':
    if os.path.exists('users.db'):
        os.remove('users.db')
        print("🗑️ Старая база данных удалена. Создается новая...")
    
    init_db()
    print("✅ База данных создана!")
    print("👑 Админ создан: login='admin', password='admin'")
    app.run(debug=True)