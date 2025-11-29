from flask import Flask, render_template, request, redirect, url_for, jsonify
import os

app = Flask(__name__)

# Store entries in memory (for simplicity)
entries = []
next_id = 1

@app.route('/')
def index():
    return render_template('index.html', entries=entries)

@app.route('/add', methods=['POST'])
def add_entry():
    global next_id
    data = request.get_json()
    entry_text = data.get('text', '').strip()
    
    if entry_text:
        entries.append({
            'id': next_id,
            'text': entry_text
        })
        next_id += 1
        return jsonify({'success': True, 'entry': entries[-1]})
    
    return jsonify({'success': False, 'error': 'Entry cannot be empty'})

@app.route('/delete/<int:entry_id>', methods=['POST'])
def delete_entry(entry_id):
    global entries
    entries = [e for e in entries if e['id'] != entry_id]
    return jsonify({'success': True})

if __name__ == '__main__':
    app.run(debug=True)
