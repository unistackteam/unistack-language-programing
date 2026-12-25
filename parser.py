from lexer import Lexer
from tokens import Token, tokentype
from typing import Callable
from enum import Enum, auto
from AST import statement, expression, program, structdeclaration, structliteral, memberexpression
from AST import expression_statement, Letstatement, functionstatement, returnstatement, blocktstatement, assingstatement, ifstatement, arrayliteral, arrayindexexpression
from AST import WHILEstatement, breakstatement, continuestatement, forstatements, importstatement, externfunctionstatement, trycatch_statement
from AST import forin_statement
from AST import infix_expression, callexpression, prefixexpression, postfixexpression
from AST import integerliteral, floatliteral, Identifierliteral, booleanLiteral, stringLiteral, nullLiteral
from AST import functionparameter

# precedence types
class PrecedenceType(Enum):
    p_LOWEST = 0
    p_or = auto()
    p_and = auto()
    p_EQUALS = auto()
    p_leasegreater = auto()
    p_sum = auto()
    p_product = auto()
    p_exponent = auto()
    p_prefix = auto()
    p_call = auto()
    p_index = auto()

# precedence mapping
precedence: dict[tokentype, PrecedenceType] = {
    tokentype.PLUS: PrecedenceType.p_sum,
    tokentype.MINUS: PrecedenceType.p_sum,
    tokentype.SLASH: PrecedenceType.p_product,
    tokentype.ASTERISK: PrecedenceType.p_product,
    tokentype.MODULUS: PrecedenceType.p_product,
    tokentype.POW: PrecedenceType.p_exponent,
    tokentype.EQ_EQ: PrecedenceType.p_EQUALS,
    tokentype.NOT_EQ: PrecedenceType.p_EQUALS,
    tokentype.Lt: PrecedenceType.p_leasegreater,
    tokentype.GT: PrecedenceType.p_leasegreater,
    tokentype.LT_EQ: PrecedenceType.p_leasegreater,
    tokentype.GT_EQ: PrecedenceType.p_leasegreater,
    tokentype.LPAREN: PrecedenceType.p_call,
    tokentype.LBRACE: PrecedenceType.p_call,
    tokentype.DOT: PrecedenceType.p_index,
    tokentype.PLUS_PLUS: PrecedenceType.p_index,
    tokentype.MINUS_MINUS: PrecedenceType.p_index,
    tokentype.LBRACKET: PrecedenceType.p_index,
    tokentype.OR: PrecedenceType.p_or,
    tokentype.AND: PrecedenceType.p_and,
}

class parser:
    def __init__(self, lexar: Lexer) -> None:
        self.lexar: Lexer = lexar

        self.errors: list[str] = []

        self.current_token: Token = None
        self.peek_token: Token = None
        self.stop_before_block = False
        self.stop_before_catch = False
        self.parsed_type_name: str | None = None

        self.prefix_parse_FNs: dict[tokentype, Callable] = {
            tokentype.IDENT: self.__parse_identifier,
            tokentype.TYPE: self.__parse_type_identifier,
            tokentype.INT: self.__parse_int_literal,
            tokentype.FLOAT: self.__parse_float_literal,
            tokentype.LPAREN: self.__parse_grouped_literal,
            tokentype.IF: self.__parse_if_statment,
            tokentype.TRUE: self.__parse_boolean,
            tokentype.FALSE: self.__parse_boolean,
            tokentype.NULL: self.__parse_null,
            tokentype.LEN: self.__parse_identifier,
            tokentype.STRING: self.__parse_string_literal,
            tokentype.MINUS: self.__parse_prefix_expression,
            tokentype.BANG: self.__parse_prefix_expression,
            tokentype.LBRACKET: self.__parse_array_literal,
        }

        self.infix_parse_FNs: dict[tokentype, Callable] = {
            tokentype.PLUS: self.__parse_infix_expression,
            tokentype.MINUS: self.__parse_infix_expression,
            tokentype.SLASH: self.__parse_infix_expression,
            tokentype.ASTERISK: self.__parse_infix_expression,
            tokentype.MODULUS: self.__parse_infix_expression,
            tokentype.POW: self.__parse_infix_expression,
            tokentype.EQ_EQ: self.__parse_infix_expression,
            tokentype.NOT_EQ: self.__parse_infix_expression,
            tokentype.Lt: self.__parse_infix_expression,
            tokentype.GT: self.__parse_infix_expression,
            tokentype.LT_EQ: self.__parse_infix_expression,
            tokentype.GT_EQ: self.__parse_infix_expression,
            tokentype.LPAREN: self.__parse_call_expression,
            tokentype.LBRACE: self.__parse_struct_literal,
            tokentype.DOT: self.__parse_member_expression,
            tokentype.PLUS_PLUS: self.__parse_postfix_expression,
            tokentype.MINUS_MINUS: self.__parse_postfix_expression,
            tokentype.LBRACKET: self.__parse_array_index_expression,
            tokentype.OR: self.__parse_infix_expression,
            tokentype.AND: self.__parse_infix_expression,
        }

        self.__next_token()
        self.__next_token()

    def __next_token(self) -> None:
        self.current_token = self.peek_token
        self.peek_token = self.lexar.next_token()
    
    def __current_token_is(self, tt: tokentype) -> bool:
        return self.current_token.type == tt
    
    def __peek_token_is(self, tt: tokentype) -> bool:
        return self.peek_token.type == tt

    def __peek_token_is_assignment(self) -> bool:
        assignment_operator: list[tokentype] = [
            tokentype.EQ,
            tokentype.PLUS_EQ,
            tokentype.MINUS_EQ,
            tokentype.MUL_EQ,
            tokentype.DIV_EQ
        ]

        return self.peek_token.type in assignment_operator
    
    def __expect_peek(self, tt: tokentype) -> bool:
        if self.__peek_token_is(tt):
            self.__next_token()
            return True
        else:
            self.__peek_error(tt)
            return False

    def __current_precedence(self) -> PrecedenceType:
        prec = precedence.get(self.current_token.type)
        if prec is not None:
            return prec
        return PrecedenceType.p_LOWEST

    def __peek_precedence(self) -> PrecedenceType:
        prec = precedence.get(self.peek_token.type)
        if prec is not None:
            return prec
        return PrecedenceType.p_LOWEST
    
    def __peek_error(self, tt):
        self.errors.append(
            f"Line {self.peek_token.line_no}, Pos {self.peek_token.position}: "
            f"expected {tt}, got {self.peek_token.type} ({self.peek_token.literal})"
        )

    def __no_prefix_parse_FN_error(self, tt: tokentype) -> None:
        self.errors.append(
            f"Line {self.current_token.line_no}, Pos {self.current_token.position}: "
            f"no prefix parse function for {tt} found"
        )

    def parse_program(self) -> program:
        progaram: program = program()

        while self.current_token.type != tokentype.EOF:
            stmt: statement = self.__parse_statement()
            if stmt is not None:
                progaram.statements.append(stmt)    
            self.__next_token()

        imports = [stmt for stmt in progaram.statements if isinstance(stmt, importstatement)]
        functions = [stmt for stmt in progaram.statements if isinstance(stmt, functionstatement)]
        other_statements = [
            stmt for stmt in progaram.statements
            if not isinstance(stmt, (importstatement, functionstatement))
        ]
        prototypes = [
            functionstatement(
                parameters=fn.parameters,
                body=None,
                name=fn.name,
                return_type=fn.returt_type,
                exported=fn.exported,
                is_prototype=True,
            )
            for fn in functions
        ]
        progaram.statements = imports + prototypes + functions + other_statements

        return progaram
    
    def __parse_statement(self) -> statement:
        if self.current_token.type == tokentype.SEMICOLON:
            return None
        
        if self.current_token.type == tokentype.IDENT:
            if self.__peek_token_is_assignment():
                return self.__parse_assignment_statement()
            
            if self.peek_token.type == tokentype.LBRACKET:
                expr = self.__parse_expression(PrecedenceType.p_LOWEST)
                if self.__peek_token_is_assignment():
                    stmt = assingstatement()
                    stmt.ident = expr  
                    self.__next_token()
                    stmt.operator = self.current_token.literal
                    self.__next_token()
                    stmt.right_value = self.__parse_expression(PrecedenceType.p_LOWEST)
                    if self.__peek_token_is(tokentype.SEMICOLON):
                        self.__next_token()
                    return stmt
                else:
                    if self.__peek_token_is(tokentype.SEMICOLON):
                        self.__next_token()
                    return expression_statement(expr=expr)
            
        match self.current_token.type:
            case tokentype.LOCAL:
                return self.__parse_Let_statement()
            case tokentype.DEF_KW:
                return self.__parse_function_statement()
            case tokentype.EXPORT:
                return self.__parse_exported_function()
            case tokentype.TRY:
                return self.__parse_trycatch_statement()
            case tokentype.RETURN:
                return self.__parse_return_statement()
            case tokentype.WHILE:
                return self.__parse_while_statement()
            case tokentype.CONTINUE:
                return self.__parse_continue_statement()
            case tokentype.BREAK:
                return self.__parse_break_statement()
            case tokentype.FOR: 
                return self.__parse_for_statement()
            case tokentype.IMPORT:
                return self.__parse_import_statement()
            case tokentype.EXTERN:
                return self.__parse_extern_function_statement()
            case tokentype.TYPE_KW:
                return self.__parse_struct_declaration()
            case _:
                return self.__parse_expression_statement()

    def __parse_expression_statement(self) -> expression_statement:
        expr = self.__parse_expression(PrecedenceType.p_LOWEST)

        if self.__peek_token_is_assignment():
            stmt = assingstatement()
            stmt.ident = expr
            self.__next_token()
            stmt.operator = self.current_token.literal
            self.__next_token()
            stmt.right_value = self.__parse_expression(PrecedenceType.p_LOWEST)
            if self.__peek_token_is(tokentype.SEMICOLON):
                self.__next_token()
            return stmt
    
        if self.__peek_token_is(tokentype.SEMICOLON):
            self.__next_token()

        stmt: expression_statement = expression_statement(expr=expr)
        return stmt
    
    def __parse_Let_statement(self) -> Letstatement:
        stmt: Letstatement = Letstatement()

        if not self.__expect_peek(tokentype.IDENT):
            return None
        
        stmt.name = Identifierliteral(value=self.current_token.literal)

        if not self.__expect_peek(tokentype.COLON):
            return None
        
        if not self.__expect_peek_type():
            return None
        
        stmt.value_type = self.parsed_type_name

        if not self.__expect_peek(tokentype.EQ):
            return None
        
        self.__next_token()

        stmt.value = self.__parse_expression(PrecedenceType.p_LOWEST)

        if not self.__expect_peek(tokentype.SEMICOLON):            
            return None

        return stmt
    
    def __parse_function_statement(self) -> functionstatement:
        stmt: functionstatement = functionstatement()

        if not self.__expect_peek(tokentype.IDENT):
            return None
        
        stmt.name = Identifierliteral(value=self.current_token.literal)

        if not self.__expect_peek(tokentype.LPAREN):
            return None
        
        stmt.parameters = self.__parse_function_parameter()
        
        if not self.__expect_peek(tokentype.ARROW):
            return None
        
        if not self.__expect_peek_type():
            return None
        
        stmt.returt_type = self.parsed_type_name

        if not self.__expect_peek(tokentype.LBRACE):
            return None
        
        stmt.body = self.__parse_block_statement()

        return stmt

    def __parse_exported_function(self) -> functionstatement:
        if not self.__expect_peek(tokentype.DEF_KW):
            return None
        function = self.__parse_function_statement()
        if function is not None:
            function.exported = True
        return function

    def __parse_function_parameter(self) -> list[functionparameter]:
        params: list[functionparameter] = []

        if self.__peek_token_is(tokentype.RPAREN):
            self.__next_token()
            return params

        self.__next_token()

        first_param: functionparameter = functionparameter(name=self.current_token.literal)

        if not self.__expect_peek(tokentype.COLON):
            return None

        self.__next_token()

        first_param.value_type = self.__parse_type_suffix()
        params.append(first_param)

        while self.__peek_token_is(tokentype.COMMA):
            self.__next_token()
            self.__next_token()

            param: functionparameter = functionparameter(name=self.current_token.literal)

            if not self.__expect_peek(tokentype.COLON):
                return None

            self.__next_token()

            param.value_type = self.__parse_type_suffix()
            params.append(param)

        if not self.__expect_peek(tokentype.RPAREN):
            return None

        return params
    
    def __parse_return_statement(self) -> returnstatement:
            stmt: returnstatement = returnstatement()

            if self.__peek_token_is(tokentype.SEMICOLON):
                self.__next_token()
                stmt.return_value = None
                return stmt

            self.__next_token()
            stmt.return_value = self.__parse_expression(PrecedenceType.p_LOWEST)

            if not self.__expect_peek(tokentype.SEMICOLON):
                return None

            return stmt

    def __parse_block_statement(self) -> blocktstatement:
        block_stmt: blocktstatement = blocktstatement()

        self.__next_token()

        while not self.__current_token_is(tokentype.RBRACE) and not self.__current_token_is(tokentype.EOF):
            stmt: statement = self.__parse_statement()
            if stmt is not None:
                block_stmt.statements.append(stmt)

            self.__next_token()

        return block_stmt

    def __parse_assignment_statement(self) -> assingstatement:
        stmt: assingstatement = assingstatement()

        stmt.ident = Identifierliteral(value=self.current_token.literal)

        self.__next_token()

        stmt.operator = self.current_token.literal
        self.__next_token()

        stmt.right_value = self.__parse_expression(PrecedenceType.p_LOWEST)
        
        return stmt
    
    def __parse_array_literal(self) -> arrayliteral:
        return arrayliteral(elements=self.__parse_expression_list(tokentype.RBRACKET))
    
    def __parse_array_index_expression(self, array: expression) -> arrayindexexpression:
        expr = arrayindexexpression(array=array)
        
        self.__next_token()
        expr.index = self.__parse_expression(PrecedenceType.p_LOWEST)
        
        if not self.__expect_peek(tokentype.RBRACKET):
            return None
        
        return expr
    
    def __parse_if_statment(self) -> ifstatement:
        condition: expression = None
        consesquence: blocktstatement = None
        alternative: blocktstatement = None

        self.__next_token()

        condition = self.__parse_expression_before_block()

        if not self.__expect_peek(tokentype.LBRACE):
            return None

        consesquence = self.__parse_block_statement()

        if self.__peek_token_is(tokentype.ELSE):
            self.__next_token()

            if self.current_token.literal in ("elif", "وإلا_إذا"):
                nested_if = self.__parse_elif_clause()
                if nested_if is None:
                    return None
                alternative = blocktstatement(statements=[nested_if])
            elif self.__peek_token_is(tokentype.IF):
                self.__next_token()
                nested_if = self.__parse_if_statment()
                if nested_if is None:
                    return None
                alternative = blocktstatement(statements=[nested_if])
            else:
                if not self.__expect_peek(tokentype.LBRACE):
                    return None
                alternative = self.__parse_block_statement()

        return ifstatement(condition=condition, consesquence=consesquence, alternative=alternative)

    def __parse_elif_clause(self) -> ifstatement:
        self.__next_token()
        condition = self.__parse_expression_before_block()
        if not self.__expect_peek(tokentype.LBRACE):
            return None
        consequence = self.__parse_block_statement()
        alternative = None

        if self.__peek_token_is(tokentype.ELSE):
            self.__next_token()
            if self.current_token.literal in ("elif", "وإلا_إذا"):
                nested_if = self.__parse_elif_clause()
                if nested_if is None:
                    return None
                alternative = blocktstatement(statements=[nested_if])
            elif self.__peek_token_is(tokentype.IF):
                self.__next_token()
                nested_if = self.__parse_if_statment()
                if nested_if is None:
                    return None
                alternative = blocktstatement(statements=[nested_if])
            else:
                if not self.__expect_peek(tokentype.LBRACE):
                    return None
                alternative = self.__parse_block_statement()

        return ifstatement(condition, consequence, alternative)

    def __parse_while_statement(self) -> WHILEstatement:
        condition: expression = None
        body: blocktstatement = None

        self.__next_token()

        condition = self.__parse_expression_before_block()

        if not self.__expect_peek(tokentype.LBRACE):
            return None

        body = self.__parse_block_statement()

        return WHILEstatement(condition=condition, body=body)

    def __parse_break_statement(self) -> breakstatement:
        if self.__peek_token_is(tokentype.SEMICOLON):
            self.__next_token()
        return breakstatement()
    
    def __parse_continue_statement(self) -> continuestatement:
        if self.__peek_token_is(tokentype.SEMICOLON):
            self.__next_token()
        return continuestatement()
    
    def __parse_for_statement(self) -> statement:
        if not self.__peek_token_is(tokentype.LPAREN):
            return self.__parse_for_in_statement()
        stmt = forstatements()

        if not self.__expect_peek(tokentype.LPAREN):
            return None
        
        if not self.__expect_peek(tokentype.LOCAL):
            return None
        
        stmt.var_declaration = self.__parse_Let_statement()

        self.__next_token()

        stmt.condition = self.__parse_expression(PrecedenceType.p_LOWEST)

        if not self.__expect_peek(tokentype.SEMICOLON):
            return None
        
        self.__next_token()
        
        stmt.action = self.__parse_expression(PrecedenceType.p_LOWEST)

        if not self.__expect_peek(tokentype.RPAREN):
            return None

        if not self.__expect_peek(tokentype.LBRACE):
            return None

        stmt.body = self.__parse_block_statement()

        return stmt

    def __parse_for_in_statement(self) -> forin_statement:
        if not self.__expect_peek(tokentype.IDENT):
            return None
        variable_name = self.current_token.literal
        if not self.__expect_peek(tokentype.IN):
            return None
        self.__next_token()
        iterable = self.__parse_expression_before_block()
        if not self.__expect_peek(tokentype.LBRACE):
            return None
        body = self.__parse_block_statement()
        return forin_statement(variable_name, iterable, body)

    def __parse_trycatch_statement(self) -> trycatch_statement:
        self.__next_token()
        previous = self.stop_before_catch
        self.stop_before_catch = True
        try:
            expression_value = self.__parse_expression(PrecedenceType.p_LOWEST)
        finally:
            self.stop_before_catch = previous
        if not self.__expect_peek(tokentype.CATCH):
            return None
        if not self.__expect_peek(tokentype.IDENT):
            return None
        error_name = self.current_token.literal
        if not self.__expect_peek(tokentype.LBRACE):
            return None
        catch_body = self.__parse_block_statement()
        return trycatch_statement(expression_value, error_name, catch_body)

    def __parse_import_statement(self) -> importstatement:
        if not self.__expect_peek(tokentype.STRING):
            return None

        stmt: importstatement = importstatement(file_path=self.current_token.literal)

        if not self.__expect_peek(tokentype.SEMICOLON):
            return None
        
        return stmt

    def __parse_extern_function_statement(self) -> externfunctionstatement:
        if not self.__expect_peek(tokentype.STRING):
            return None
        library_path = self.current_token.literal

        if not self.__expect_peek(tokentype.DEF_KW):
            return None
        if not self.__expect_peek(tokentype.IDENT):
            return None
        name = self.current_token.literal

        if not self.__expect_peek(tokentype.LPAREN):
            return None
        parameters = self.__parse_function_parameter()
        if parameters is None:
            return None

        if not self.__expect_peek(tokentype.ARROW):
            return None
        if not self.__expect_peek_type():
            return None
        return_type = self.parsed_type_name

        if not self.__expect_peek(tokentype.SEMICOLON):
            return None

        return externfunctionstatement(
            library_path=library_path,
            name=name,
            parameters=parameters,
            return_type=return_type,
        )

    def __expect_peek_type(self) -> bool:
        if self.peek_token.type in (tokentype.TYPE, tokentype.IDENT):
            self.__next_token()
            self.parsed_type_name = self.__parse_type_suffix()
            return True
        self.__peek_error(tokentype.TYPE)
        return False

    def __parse_type_suffix(self) -> str:
        type_name = self.current_token.literal
        if not self.__peek_token_is(tokentype.Lt):
            return type_name
        self.__next_token()
        arguments = []
        while True:
            if self.peek_token.type not in (tokentype.TYPE, tokentype.IDENT):
                self.__peek_error(tokentype.TYPE)
                return type_name
            self.__next_token()
            arguments.append(self.__parse_type_suffix())
            if self.__peek_token_is(tokentype.COMMA):
                self.__next_token()
                continue
            if not self.__expect_peek(tokentype.GT):
                return type_name
            break
        return f"{type_name}<{', '.join(arguments)}>"

    def __parse_struct_declaration(self) -> structdeclaration:
        if not self.__expect_peek(tokentype.IDENT):
            return None
        name = self.current_token.literal

        if not self.__expect_peek(tokentype.STRUCT):
            return None
        if not self.__expect_peek(tokentype.LBRACE):
            return None

        fields: list[tuple[str, str]] = []
        self.__next_token()
        while not self.__current_token_is(tokentype.RBRACE) and not self.__current_token_is(tokentype.EOF):
            if not self.__current_token_is(tokentype.IDENT):
                self.__no_prefix_parse_FN_error(self.current_token.type)
                return None
            field_name = self.current_token.literal

            if self.__peek_token_is(tokentype.COLON):
                self.__next_token()
                self.__next_token()
            else:
                self.__next_token()
            if self.current_token.type not in (tokentype.TYPE, tokentype.IDENT):
                self.errors.append(
                    f"Line {self.current_token.line_no}, Pos {self.current_token.position}: expected field type"
                )
                return None
            fields.append((field_name, self.__parse_type_suffix()))

            if self.__peek_token_is(tokentype.SEMICOLON):
                self.__next_token()
            elif not self.__peek_token_is(tokentype.RBRACE):
                self.__peek_error(tokentype.SEMICOLON)
                return None
            self.__next_token()

        if not self.__current_token_is(tokentype.RBRACE):
            self.errors.append(f"Line {self.current_token.line_no}: expected }} at end of struct")
            return None
        return structdeclaration(name=name, fields=fields)

    def __parse_struct_literal(self, type_name: expression) -> structliteral:
        if not isinstance(type_name, Identifierliteral):
            self.errors.append("struct literal must start with a type name")
            return None

        literal = structliteral(name=type_name.value)
        if self.__peek_token_is(tokentype.RBRACE):
            self.__next_token()
            return literal

        self.__next_token()
        while True:
            if not self.__current_token_is(tokentype.IDENT):
                self.__no_prefix_parse_FN_error(self.current_token.type)
                return None
            field_name = self.current_token.literal
            if not self.__expect_peek(tokentype.COLON):
                return None
            self.__next_token()
            value = self.__parse_expression(PrecedenceType.p_LOWEST)
            literal.fields.append((field_name, value))

            if self.__peek_token_is(tokentype.COMMA):
                self.__next_token()
                if self.__peek_token_is(tokentype.RBRACE):
                    self.__next_token()
                    return literal
                self.__next_token()
                continue
            if not self.__expect_peek(tokentype.RBRACE):
                return None
            return literal

    def __parse_member_expression(self, left_node: expression) -> memberexpression:
        if not self.__expect_peek(tokentype.IDENT):
            return None
        return memberexpression(left_node=left_node, member=self.current_token.literal)
    
    def __parse_expression(self, precedence: PrecedenceType) -> expression:

        prefix_FN: Callable | None = self.prefix_parse_FNs.get(self.current_token.type)
        
        if prefix_FN is None:
            self.__no_prefix_parse_FN_error(self.current_token.type)
            return None
        
        left_expr: expression = prefix_FN()
        while (
            not self.__peek_token_is(tokentype.SEMICOLON)
            and not (self.stop_before_block and self.__peek_token_is(tokentype.LBRACE))
            and not (self.stop_before_catch and self.__peek_token_is(tokentype.CATCH))
            and precedence.value < self.__peek_precedence().value
        ):
            infix_FN: Callable | None = self.infix_parse_FNs.get(self.peek_token.type)
            if infix_FN is None:
                return left_expr
            
            self.__next_token()
            left_expr = infix_FN(left_expr)
        
        return left_expr

    def __parse_expression_before_block(self) -> expression:
        previous = self.stop_before_block
        self.stop_before_block = True
        try:
            return self.__parse_expression(PrecedenceType.p_LOWEST)
        finally:
            self.stop_before_block = previous

    def __parse_infix_expression(self, left_node: expression) -> expression:
        infix_expr: infix_expression = infix_expression(left_node=left_node, operator=self.current_token.literal)
        
        precedence = self.__current_precedence()

        self.__next_token()

        infix_expr.right_node = self.__parse_expression(precedence)
        return infix_expr

    def __parse_postfix_expression(self, left_node: expression) -> postfixexpression:
        return postfixexpression(left_node=left_node, operator=self.current_token.literal)
    
    def __parse_grouped_literal(self) -> expression:
        self.__next_token() 

        expr: expression = self.__parse_expression(PrecedenceType.p_LOWEST)

        if not self.__expect_peek(tokentype.RPAREN):
            return None
        
        return expr 

    def __parse_call_expression(self, function: expression) -> callexpression:
        expr: callexpression = callexpression(function=function)
        expr.argument = self.__parse_expression_list(tokentype.RPAREN)  

        return expr

    def __parse_expression_list(self, end: tokentype) -> list[expression]:
        e_list: list[expression] = []

        if self.__peek_token_is(end):
            self.__next_token()
            return e_list
        
        self.__next_token()

        e_list.append(self.__parse_expression(PrecedenceType.p_LOWEST))

        while self.__peek_token_is(tokentype.COMMA):
            self.__next_token()
            self.__next_token()

            e_list.append(self.__parse_expression(PrecedenceType.p_LOWEST))

        if not self.__expect_peek(end):
            return None

        return e_list

    def __parse_prefix_expression(self) -> prefixexpression:
        prefix_expr: prefixexpression = prefixexpression(operator=self.current_token.literal)

        self.__next_token()

        prefix_expr.right_node = self.__parse_expression(PrecedenceType.p_prefix)

        return prefix_expr

    def __parse_identifier(self) -> Identifierliteral:
        return Identifierliteral(value=self.current_token.literal)

    def __parse_type_identifier(self) -> Identifierliteral:
        return Identifierliteral(value=self.current_token.literal)
    
    def __parse_int_literal(self) -> expression:
        INT_LIT: integerliteral = integerliteral()
        try:
            INT_LIT.value = int(self.current_token.literal)
        except:
            self.errors.append(f"could not parse {self.current_token.literal} as an integer")
            return None
        return INT_LIT
    
    def __parse_float_literal(self) -> expression:
        FLOAT_LIT: floatliteral = floatliteral()

        try:
            FLOAT_LIT.value = float(self.current_token.literal)
        except:
            self.errors.append(f"could not parse {self.current_token.literal} as an float")
            return None
        
        return FLOAT_LIT

    def __parse_boolean(self) -> booleanLiteral:
        return booleanLiteral(value=self.__current_token_is(tokentype.TRUE))

    def __parse_null(self) -> nullLiteral:
        return nullLiteral()

    def __parse_string_literal(self) -> stringLiteral:
        return stringLiteral(value=self.current_token.literal)