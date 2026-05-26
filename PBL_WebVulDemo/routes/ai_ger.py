from flask import Flask, request, jsonify
import google.generativeai as genai

app = Flask(__name__)

GEMINI_API_KEY = "hihi"
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-pro')

@app.route('/api/gemini', methods=['POST'])
def call_gemini():
    api_key = request.headers.get('X-API-Key')
    if api_key == GEMINI_API_KEY:
        data = request.get_json()
        prompt = data.get('prompt')
        if prompt:
            try:
                response = model.generate_content(prompt)
                return jsonify({'response': response.text})
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        else:
            return jsonify({'error'}), 400
    else:
        return jsonify({'error': 'API key không hợp lệ'}), 401

if __name__ == '__main__':
    app.run(debug=True)