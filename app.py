from flask import Flask, render_template, session, request, jsonify
import requests
import openai
import google.generativeai as genai
import anthropic
import os
from database import get_db, init_db, close_connection
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = 'faff10d392a981396baa1e270315a7240476ae4e73156092f82a848b7bc21ade'

# Initialize database
init_db(app)
app.teardown_appcontext(close_connection)

# ---------------------------
# Routes for pages
# ---------------------------
# ---------------------------
# Protect routes that require login
# ---------------------------

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return render_template('login.html')  # redirect to login page
        return f(*args, **kwargs)
    return decorated_function


@app.route("/")
def home():
    return render_template('loader_page.html')

@app.route("/homepage")
@login_required
def index():
    return render_template('index.html', name=session.get('user_email', 'user'))

@app.route("/signup")
def signup():
    return render_template('signup.html')

@app.route("/login")
def login():
    return render_template('login.html')
# ---------------------------
# Authentication routes
# ---------------------------

@app.route('/api/signup', methods=['POST'])
def signup_api():
    data = request.get_json()
    email = data.get('email')
    full_name = data.get('full_name')
    password = data.get('password')
    confirm_password = data.get('confirm_password')

    if not email or not password or not confirm_password:
        return jsonify({'error': 'All fields required'}), 400
    if password != confirm_password:
        return jsonify({'error': 'Passwords do not match'}), 400

    db = get_db()
    cursor = db.cursor()
    # Check if email already exists
    cursor.execute('SELECT id FROM users WHERE email = ?', (email,))
    if cursor.fetchone():
        return jsonify({'error': 'Email already registered'}), 400

    hashed = generate_password_hash(password)
    cursor.execute('INSERT INTO users (email, full_name, password_hash) VALUES (?, ?, ?)',
                   (email, full_name, hashed))
    db.commit()
    user_id = cursor.lastrowid

    # Create empty entry in user_keys for this user
    cursor.execute('INSERT INTO user_keys (user_id, openai_key, gemini_key, claude_key, openrouter_key) VALUES (?, ?, ?, ?, ?)',
                   (user_id, '', '', '', ''))
    db.commit()

    # Log the user in (store user_id in session)
    session['user_id'] = user_id
    session['user_email'] = email

    return jsonify({'status': 'ok', 'redirect': '/homepage'})

@app.route('/api/login', methods=['POST'])
def login_api():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    remember = data.get('remember', False)

    if not email or not password:
        return jsonify({'error': 'Email and password required'}), 400

    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT id, email, full_name, password_hash FROM users WHERE email = ?', (email,))
    user = cursor.fetchone()
    if not user or not check_password_hash(user['password_hash'], password):
        return jsonify({'error': 'Invalid email or password'}), 401

    session['user_id'] = user['id']
    session['user_email'] = user['email']
    if remember:
        session.permanent = True

    return jsonify({'status': 'ok', 'redirect': '/homepage'})

@app.route('/api/logout', methods=['POST'])
def logout_api():
    session.clear()
    return jsonify({'status': 'ok', 'redirect': '/login'})

@app.route("/chat")
@login_required
def chat():
    return render_template('chat.html')

@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html')

@app.route('/api-keys')
@login_required
def api_keys():
    return render_template('api_keys.html')

@app.route('/tools/code-generator')
@login_required
def code_generator():
    return render_template('code_generator.html')

@app.route('/tools/image-generator')
@login_required
def image_generator():
    return render_template('image_generator.html')

# ---------------------------
# Save API keys to database
# ---------------------------
@app.route('/save-keys', methods=['POST'])
@login_required
def save_keys():
    data = request.get_json()
    user_id = session.get('user_id')

    openai_key = (data.get('openai_key') or '').strip()
    gemini_key = (data.get('gemini_key') or '').strip()
    claude_key = (data.get('claude_key') or '').strip()
    openrouter_key = (data.get('openrouter_key') or '').strip()

    # Correct common paste mistakes where an OpenRouter key was entered into the OpenAI field.
    if openai_key.startswith('sk-or-') and not openrouter_key:
        openrouter_key = openai_key
        openai_key = ''

    # If the user accidentally pasted an OpenAI key into the OpenRouter field,
    # keep it under the OpenAI key column instead of saving a blank OpenRouter key.
    if openrouter_key and openrouter_key.startswith('sk-') and not openrouter_key.startswith('sk-or-') and not openai_key:
        openai_key = openrouter_key
        openrouter_key = ''

    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute('''
            INSERT INTO user_keys (user_id, openai_key, gemini_key, claude_key, openrouter_key)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                openai_key = excluded.openai_key,
                gemini_key = excluded.gemini_key,
                claude_key = excluded.claude_key,
                openrouter_key = excluded.openrouter_key
        ''', (user_id,
              openai_key,
              gemini_key,
              claude_key,
              openrouter_key))
        db.commit()
        return jsonify({'status': 'ok'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# ---------------------------
# Get saved keys (for API Keys page)
# ---------------------------
@app.route('/get-saved-keys')
@login_required
def get_saved_keys():
    user_id = session.get('user_id')
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT openai_key, gemini_key, claude_key, openrouter_key FROM user_keys WHERE user_id = ?', (user_id,))
    row = cursor.fetchone()
    if row:
        openai_key = row['openai_key'] or ''
        gemini_key = row['gemini_key'] or ''
        claude_key = row['claude_key'] or ''
        openrouter_key = row['openrouter_key'] or ''

        # Fix existing rows where the OpenRouter key was accidentally stored under OpenAI.
        if openai_key.startswith('sk-or-') and not openrouter_key:
            openrouter_key = openai_key
            openai_key = ''
            cursor.execute('UPDATE user_keys SET openai_key = ?, openrouter_key = ? WHERE user_id = ?',
                           (openai_key, openrouter_key, user_id))
            db.commit()
        elif openrouter_key and openrouter_key.startswith('sk-') and not openrouter_key.startswith('sk-or-') and not openai_key:
            openai_key = openrouter_key
            openrouter_key = ''
            cursor.execute('UPDATE user_keys SET openai_key = ?, openrouter_key = ? WHERE user_id = ?',
                           (openai_key, openrouter_key, user_id))
            db.commit()

        return jsonify({
            'openai_key': openai_key,
            'gemini_key': gemini_key,
            'claude_key': claude_key,
            'openrouter_key': openrouter_key,
            'has_keys': True
        })
    return jsonify({'has_keys': False})

# ---------------------------
# Chat endpoint (reads key from database)
# ---------------------------
@app.route('/chat/send', methods=['POST'])
@login_required
def chat_send():
    data = request.get_json()
    user_message = data.get('message')
    provider = data.get('provider', 'openrouter')

    if not user_message:
        return jsonify({'error': 'No message'}), 400

    # Get keys from database
    user_id = session.get('user_id')
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM user_keys WHERE user_id = ?', (user_id,))
    keys = cursor.fetchone()

    try:
        if provider == 'openrouter':
            key = keys['openrouter_key'] if keys else None
            if not key:
                return jsonify({'error': 'OpenRouter API key missing. Please add it in API Keys.'}), 400
            response = requests.post(
                url='https://openrouter.ai/api/v1/chat/completions',
                headers={
                    'Authorization': f'Bearer {key}',
                    'Content-Type': 'application/json',
                },
                json={
                    'model': 'openai/gpt-3.5-turbo',
                    'messages': [{'role': 'user', 'content': user_message}]
                }
            )
            if response.status_code != 200:
                return jsonify({'error': f'OpenRouter error: {response.text}'}), 500
            reply = response.json()['choices'][0]['message']['content']

        elif provider == 'openai':
            key = keys['openai_key'] if keys else None
            if not key:
                return jsonify({'error': 'OpenAI API key missing'}), 400
            openai.api_key = key
            resp = openai.ChatCompletion.create(
                model='gpt-3.5-turbo',
                messages=[{'role': 'user', 'content': user_message}]
            )
            reply = resp.choices[0].message.content

        elif provider == 'gemini':
            key = keys['gemini_key'] if keys else None
            if not key:
                return jsonify({'error': 'Gemini API key missing'}), 400
            genai.configure(api_key=key)
            model = genai.GenerativeModel('gemini-pro')
            resp = model.generate_content(user_message)
            reply = resp.text

        elif provider == 'claude':
            key = keys['claude_key'] if keys else None
            if not key:
                return jsonify({'error': 'Claude API key missing'}), 400
            client = anthropic.Anthropic(api_key=key)
            resp = client.messages.create(
                model='claude-3-haiku-20240307',
                max_tokens=1024,
                messages=[{'role': 'user', 'content': user_message}]
            )
            reply = resp.content[0].text

        else:
            return jsonify({'error': 'Unknown provider'}), 400
        # Inside /chat/send, after receiving the reply, before returning the response to the frontend
        # Save user message
        cursor.execute('''
            INSERT INTO conversations (user_id, role, content, provider)
            VALUES (?, ?, ?, ?)
''', (user_id, 'user', user_message, provider))
        # Save AI reply
        cursor.execute('''
         INSERT INTO conversations (user_id, role, content, provider)
                       VALUES (?, ?, ?, ?)
                       ''', (user_id, 'assistant', reply, provider))
        db.commit()

        return jsonify({'reply': reply})

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ---------------------------
# Debug endpoint (optional)
# ---------------------------
@app.route('/get-keys')
@login_required
def get_keys():
    user_id = session.get('user_id')
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT openai_key, gemini_key, claude_key, openrouter_key FROM user_keys WHERE user_id = ?', (user_id,))
    row = cursor.fetchone()
    if row:
        return jsonify({
            'openai': bool(row['openai_key']),
            'gemini': bool(row['gemini_key']),
            'claude': bool(row['claude_key']),
            'openrouter': bool(row['openrouter_key'])
        })
    return jsonify({'error': 'No keys found'})
# ---------------------------
# Chat history endpoint
# ---------------------------
@app.route('/chat/history', methods=['GET'])
@login_required
def chat_history():
    user_id = session['user_id']
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''
        SELECT role, content, created_at FROM conversations
        WHERE user_id = ?
        ORDER BY created_at ASC
        LIMIT 100
    ''', (user_id,))
    rows = cursor.fetchall()
    history = [{'role': row['role'], 'content': row['content'], 'timestamp': row['created_at']} for row in rows]
    return jsonify(history)

@app.route('/chat/clear', methods=['POST'])
@login_required
def clear_chat():
    user_id = session['user_id']
    db = get_db()
    cursor = db.cursor()
    cursor.execute('DELETE FROM conversations WHERE user_id = ?', (user_id,))
    db.commit()
    return jsonify({'status': 'ok'})
# --------------------
# tool for development
# --------------------
@app.route('/tools/generate-code', methods=['POST'])
@login_required
def generate_code():
    data = request.get_json()
    description = data.get('description')
    language = data.get('language')
    complexity = data.get('complexity')
    provider = data.get('provider', 'openrouter')   # get selected provider

    if not description or not language:
        return jsonify({'error': 'Description and language are required'}), 400

    # Get all keys for this user
    user_id = session['user_id']
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM user_keys WHERE user_id = ?', (user_id,))
    keys = cursor.fetchone()
    if not keys:
        return jsonify({'error': 'No API keys found. Please add at least one key in API Keys.'}), 400

    # Build prompt for code generation (same as before)
    complexity_text = {
        'Simple (snippet)': 'a short code snippet',
        'Intermediate (function/module)': 'a complete function or module',
        'Advanced (full component/script)': 'a full working script or component'
    }.get(complexity, 'a code snippet')

    prompt = f"""Generate only the code, no explanations or extra text.
Language: {language}
Complexity: {complexity_text}
Task: {description}

Output ONLY the code, properly formatted. Do not include backticks or language names."""

    try:
        # ----- OpenRouter -----
        if provider == 'openrouter':
            key = keys['openrouter_key']
            if not key:
                return jsonify({'error': 'OpenRouter API key missing. Please add it in API Keys.'}), 400
            response = requests.post(
                url='https://openrouter.ai/api/v1/chat/completions',
                headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
                json={'model': 'openai/gpt-3.5-turbo', 'messages': [{'role': 'user', 'content': prompt}]}
            )
            if response.status_code != 200:
                return jsonify({'error': f'OpenRouter error: {response.text}'}), 500
            reply = response.json()['choices'][0]['message']['content']

        # ----- OpenAI -----
        elif provider == 'openai':
            key = keys['openai_key']
            if not key:
                return jsonify({'error': 'OpenAI API key missing. Please add it in API Keys.'}), 400
            openai.api_key = key
            resp = openai.ChatCompletion.create(
                model='gpt-3.5-turbo',
                messages=[{'role': 'user', 'content': prompt}]
            )
            reply = resp.choices[0].message.content

        # ----- Gemini -----
        elif provider == 'gemini':
            key = keys['gemini_key']
            if not key:
                return jsonify({'error': 'Gemini API key missing. Please add it in API Keys.'}), 400
            genai.configure(api_key=key)
            model = genai.GenerativeModel('gemini-pro')
            resp = model.generate_content(prompt)
            reply = resp.text

        # ----- Claude -----
        elif provider == 'claude':
            key = keys['claude_key']
            if not key:
                return jsonify({'error': 'Claude API key missing. Please add it in API Keys.'}), 400
            client = anthropic.Anthropic(api_key=key)
            resp = client.messages.create(
                model='claude-3-haiku-20240307',
                max_tokens=1024,
                messages=[{'role': 'user', 'content': prompt}]
            )
            reply = resp.content[0].text

        else:
            return jsonify({'error': 'Unknown provider'}), 400

        # Clean up markdown code fences if present
        if reply.startswith('```'):
            lines = reply.split('\n')
            reply = '\n'.join(lines[1:-1])

        return jsonify({'code': reply})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/tools/generate-image', methods=['POST'])
@login_required
def generate_image():
    data = request.get_json()
    prompt = data.get('prompt')
    model = data.get('model', 'openai/dall-e-3')   # must be the full OpenRouter model ID
    size = data.get('size', '1024x1024')
    quality = data.get('quality', 'standard')

    if not prompt:
        return jsonify({'error': 'Prompt is required'}), 400

    user_id = session['user_id']
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT openrouter_key, openai_key FROM user_keys WHERE user_id = ?', (user_id,))
    keys = cursor.fetchone()
    if not keys:
        return jsonify({'error': 'API key missing. Please add an OpenRouter or OpenAI key.'}), 400

    # Prefer OpenRouter key
    key = keys['openrouter_key'] or keys['openai_key']
    if not key:
        return jsonify({'error': 'No valid API key found. Please add an OpenRouter or OpenAI key.'}), 400

    # Check if using OpenRouter (key starts with sk-or-) or direct OpenAI
    is_openrouter = key.startswith('sk-or-')

    size_map = {
        '1024x1024': '1024x1024',
        '1792x1024': '1792x1024',
        '1024x1792': '1024x1792'
    }
    api_size = size_map.get(size, '1024x1024')

    try:
        if is_openrouter:
            # OpenRouter API call for image generation (DALL-E models)
            response = requests.post(
                url='https://openrouter.ai/api/v1/chat/completions',
                headers={
                    'Authorization': f'Bearer {key}',
                    'Content-Type': 'application/json',
                },
                json={
                    'model': model,   # e.g., "openai/dall-e-3"
                    'messages': [{'role': 'user', 'content': prompt}],
                    'size': api_size,
                    'quality': quality,
                    'n': 1
                }
            )
            if response.status_code != 200:
                # Log the error for debugging
                print("OpenRouter image error:", response.text)
                return jsonify({'error': f'OpenRouter image error: {response.text}'}), 500

            result = response.json()
            # The image URL is returned in choices[0].message.content
            image_url = result['choices'][0]['message']['content']
            # Sometimes it may be wrapped in markdown like ![alt](url)
            if image_url.startswith('!['):
                import re
                match = re.search(r'\((.*?)\)', image_url)
                if match:
                    image_url = match.group(1)
            return jsonify({'image_url': image_url})

        else:
            # Use OpenAI's dedicated image generation endpoint
            openai.api_key = key
            # OpenAI expects model names: 'dall-e-2' or 'dall-e-3'
            openai_model = 'dall-e-3' if 'dall-e-3' in model else 'dall-e-2'
            resp = openai.Image.create(
                prompt=prompt,
                model=openai_model,
                size=api_size,
                quality=quality,
                n=1
            )
            image_url = resp['data'][0]['url']
            return jsonify({'image_url': image_url})

    except Exception as e:
        print("Image generation exception:", str(e))
        return jsonify({'error': str(e)}), 500
    
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)