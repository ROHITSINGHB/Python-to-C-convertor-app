def parse_tokens(tokens):
    """
    Parse tokens into structured statements, now with 'else' support.
    """
    parsed = []
    i = 0
    while i < len(tokens):
        token = tokens[i]

        # Assignment
        if token.startswith('IDENTIFIER:') and i + 1 < len(tokens) and tokens[i + 1] == '=':
            var_name = token.split(':', 1)[1]
            i += 2  # Skip IDENTIFIER and =
            val_tokens = []
            while i < len(tokens) and tokens[i] != 'NEWLINE':
                val_tokens.append(tokens[i])
                i += 1
            if not val_tokens:
                raise SyntaxError(f"Expected value after '=' at index {i}")
            val_expr = convert_expr_tokens(val_tokens)
            parsed.append({'type': 'assignment', 'var': var_name, 'val': val_expr})
            if i < len(tokens) and tokens[i] == 'NEWLINE':
                i += 1
            continue

        # Print
        elif token == 'PRINT':
            i += 1 # Skip PRINT
            if i < len(tokens) and tokens[i] == '(':
                i += 1 # Skip (
                val_tokens = []
                paren_level = 1
                while i < len(tokens):
                    if tokens[i] == '(':
                        paren_level += 1
                    elif tokens[i] == ')':
                        paren_level -= 1
                    
                    if paren_level == 0:
                        break
                    val_tokens.append(tokens[i])
                    i += 1

                if i >= len(tokens):
                    raise SyntaxError(f"Expected ')' in print statement")
                i += 1  # Skip final )
                
                val_expr = convert_expr_tokens(val_tokens)
                parsed.append({'type': 'print', 'value': val_expr})
                if i < len(tokens) and tokens[i] == 'NEWLINE':
                    i += 1
            else:
                raise SyntaxError(f"Expected '(' after print at index {i}")
            continue

        # If/Else
        elif token == 'IF':
            i += 1
            condition_tokens = []
            while i < len(tokens) and tokens[i] != ':':
                condition_tokens.append(tokens[i])
                i += 1
            if i >= len(tokens): raise SyntaxError(f"Expected ':' after if condition")
            i += 1  # Skip :
            condition = convert_expr_tokens(condition_tokens)
            
            if i < len(tokens) and tokens[i] == 'NEWLINE': i += 1
            
            if_block_tokens = []
            if i < len(tokens) and tokens[i] == 'INDENT':
                i += 1
                while i < len(tokens) and tokens[i] != 'DEDENT':
                    if_block_tokens.append(tokens[i])
                    i += 1
                if i >= len(tokens): raise SyntaxError(f"Expected DEDENT to close if block")
                i += 1  # Skip DEDENT
            
            if_block = parse_tokens(if_block_tokens)
            
            # Check for an 'else' block
            else_block = None
            if i < len(tokens) and tokens[i] == 'ELSE' and tokens[i+1] == ':':
                i += 2 # Skip ELSE and :
                if i < len(tokens) and tokens[i] == 'NEWLINE': i+= 1
                
                else_block_tokens = []
                if i < len(tokens) and tokens[i] == 'INDENT':
                    i += 1
                    while i < len(tokens) and tokens[i] != 'DEDENT':
                        else_block_tokens.append(tokens[i])
                        i += 1
                    if i >= len(tokens): raise SyntaxError(f"Expected DEDENT to close else block")
                    i += 1 # Skip DEDENT
                else_block = parse_tokens(else_block_tokens)

            stmt = {'type': 'if', 'condition': condition, 'if_block': if_block, 'else_block': else_block}
            parsed.append(stmt)
            continue

        # For Loop
        elif token == 'FOR':
            i += 1 # Skip FOR
            var = tokens[i].split(':', 1)[1]
            i += 2 # Skip IDENTIFIER and IN
            if tokens[i] == 'RANGE':
                i+=2 # Skip RANGE and (
                range_val = tokens[i].split(':', 1)[1]
                i+=2 # Skip NUMBER and )
            i+=1 # Skip :
            if i < len(tokens) and tokens[i] == 'NEWLINE': i += 1

            block_tokens = []
            if i < len(tokens) and tokens[i] == 'INDENT':
                i += 1
                while i < len(tokens) and tokens[i] != 'DEDENT':
                    block_tokens.append(tokens[i])
                    i += 1
                i += 1 # Skip DEDENT
            
            block = parse_tokens(block_tokens)
            parsed.append({'type': 'for', 'var': var, 'range': range_val, 'block': block})
            continue

        # Skip standalone newlines
        elif token == 'NEWLINE':
            i += 1
            continue

        else:
            raise SyntaxError(f"Unexpected token at index {i}: {token}")

    return parsed


def convert_expr_tokens(tokens):
    """
    Converts a list of expression tokens into a C-compatible string.
    e.g., ['IDENTIFIER:a', '+', 'NUMBER:5'] -> "a + 5"
    """
    expr_parts = []
    for t in tokens:
        if ':' in t:
            expr_parts.append(t.split(':', 1)[1])
        else:
            expr_parts.append(t)
    return ' '.join(expr_parts)


def infer_type(expr):
    """
    Infers the C type of an expression. If it contains a float, the whole
    expression is treated as a float.
    """
    if '"' in expr:
        return 'char*'
    if '.' in expr:
        return 'float'
    # Default to int for variables and arithmetic operations
    return 'int'


def generate_c_code(parsed_statements, indent_level=0):
    c_lines = []
    declared_vars = set()

    def find_declarations(statements):
        """Recursively find all variables that need to be declared."""
        for stmt in statements:
            if stmt['type'] == 'assignment':
                if stmt['var'] not in declared_vars:
                    var_type = infer_type(stmt['val'])
                    c_lines.append(f"int {stmt['var']};") # Simplified: declare all as int for now
                    declared_vars.add(stmt['var'])
            elif stmt['type'] == 'for':
                if stmt['var'] not in declared_vars:
                    c_lines.append(f"int {stmt['var']};")
                    declared_vars.add(stmt['var'])
            elif stmt['type'] == 'if':
                find_declarations(stmt['if_block'])
                if stmt['else_block']:
                    find_declarations(stmt['else_block'])

    if indent_level == 0:
        # First pass: find all variable declarations at the top level
        temp_declarations = []
        
        # This is a simplified approach. A real compiler would use a symbol table.
        # For now, we'll just declare all variables as int at the top of main.
        all_vars = set()
        def collect_vars(stmts):
            for stmt in stmts:
                if stmt['type'] == 'assignment': all_vars.add(stmt['var'])
                elif stmt['type'] == 'for': all_vars.add(stmt['var'])
                elif stmt['type'] == 'if':
                    collect_vars(stmt['if_block'])
                    if stmt['else_block']: collect_vars(stmt['else_block'])
        
        collect_vars(parsed_statements)
        for var in sorted(list(all_vars)):
            # Simplification: Assume all arithmetic variables are int for now.
            # A more advanced version would analyze the assigned expression.
            temp_declarations.append(f"    int {var};")
        
        c_lines.extend(temp_declarations)
        if temp_declarations:
            c_lines.append("")


    # Second pass: generate code for statements
    for stmt in parsed_statements:
        indent = '    ' * indent_level
        if stmt['type'] == 'assignment':
            c_lines.append(f"{indent}{stmt['var']} = {stmt['val']};")
        elif stmt['type'] == 'print':
            val = stmt['value']
            val_type = infer_type(val)
            format_specifier = "%d"
            if val_type == 'float':
                format_specifier = "%f"
            elif val_type == 'char*':
                format_specifier = "%s"
            c_lines.append(f"{indent}printf(\"{format_specifier}\\n\", {val});")
        elif stmt['type'] == 'if':
            c_lines.append(f"{indent}if ({stmt['condition']}) {{")
            c_lines.extend(generate_c_code(stmt['if_block'], indent_level + 1))
            c_lines.append(f"{indent}}}")
            if stmt['else_block']:
                c_lines.append(f"{indent}else {{")
                c_lines.extend(generate_c_code(stmt['else_block'], indent_level + 1))
                c_lines.append(f"{indent}}}")
        elif stmt['type'] == 'for':
            var = stmt['var']
            range_val = stmt['range']
            c_lines.append(f"{indent}for ({var} = 0; {var} < {range_val}; {var}++) {{")
            c_lines.extend(generate_c_code(stmt['block'], indent_level + 1))
            c_lines.append(f"{indent}}}")

    if indent_level == 0:
        program = ["#include <stdio.h>", ""]
        program.append("int main() {")
        program.extend(c_lines)
        program.append("    return 0;")
        program.append("}")
        return "\n".join(program)
        
    return c_lines


def tokenize_output(output):
    tokens = []
    for line in output.splitlines():
        line = line.strip()
        if line:
            tokens.append(line)
    return tokens