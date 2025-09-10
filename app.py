import subprocess
from flask import Flask, request, jsonify, render_template
from parser.parser import parse_tokens, generate_c_code, tokenize_output

# Initialize the Flask app, telling it to look for HTML files in the 'templates' folder
app = Flask(__name__, template_folder='templates')

# The path to the lexer executable that will be compiled inside the Docker container
LEXER_PATH = "./lexer/lexer.exe"

@app.route('/')
def index():
    """Serve the main HTML page."""
    return render_template('index.html')

@app.route('/convert', methods=['POST'])
def convert_code():
    """API endpoint that receives Python code and returns C code."""
    data = request.get_json()
    python_code = data.get('code', '')

    if not python_code.strip():
        return jsonify({'error': 'No code provided'}), 400

    try:
        # Run the lexer and capture its output
        lexer_process = subprocess.run(
            [LEXER_PATH],
            input=python_code,
            capture_output=True,
            text=True,
            check=True
        )
        lexer_output = lexer_process.stdout
        
        # Use your existing functions to get the C code
        tokens = tokenize_output(lexer_output)
        parsed_statements = parse_tokens(tokens)
        c_code = generate_c_code(parsed_statements)
        
        return jsonify({'c_code': c_code})

    except subprocess.CalledProcessError as e:
        return jsonify({'error': f"Lexer failed to compile the code. Details: {e.stderr}"}), 500
    except SyntaxError as e:
        return jsonify({'error': f"Parser found a syntax error: {str(e)}"}), 400
    except Exception as e:
        return jsonify({'error': f"An unexpected error occurred: {str(e)}"}), 500
    
    print("-> Script has finished loading.")

if __name__ == '__main__':
    print("-> Starting the Flask development server...")
    app.run(debug=True, host='0.0.0.0')
