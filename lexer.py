from tokens import Token, tokentype, lookup_indent
from typing import Any

class Lexer:
    def __init__(self, source: str) -> None:
            self.source = source

            self.position: int = -1
            self.read_position: int = 0  
            self.line_no: int = 1

            self.current_char: str | None = None

            self.__read_char()

    def __read_char(self) -> None:
        if self.read_position >= len(self.source):
            self.current_char = None
        else:
            self.current_char = self.source[self.read_position]
        
        self.position = self.read_position
        self.read_position += 1

    def __peek_char(self) -> str | None:
        if self.read_position >= len(self.source):
            return None
        
        return self.source[self.read_position]
    
    def __skip_whitespace(self) -> None:
        while self.current_char in [" ", "\t", "\n", "\r"]:
            if self.current_char == "\n" or self.current_char == "\r":
                self.line_no += 1
            self.__read_char()

    def __skip_comment(self) -> None:
        while self.current_char is not None and self.current_char != '\n' and self.current_char != '\r':
            self.__read_char()     

    def __new_token(self, tt: tokentype, literal: any) -> Token:
        return Token(type = tt, literal = literal, line_no = self.line_no, position = self.position)
    
    def __is_digit(self, ch: str) -> bool:
        return '0' <= ch and ch <= '9'
    
    def __is_Letter(self, ch: str) -> bool:
        if ch is None:
            return False
        return ch.isalpha() or ch == '_'
    
    def __read_number(self) -> Token:
        start_pos: int = self.position
        dot_count: int = 0
        output: str = ""
        while self.__is_digit(self.current_char) or self.current_char == ".":
            if self.current_char == '.':
                dot_count += 1

            if dot_count > 1:
                print(f"to many decimals in number on line {self.line_no} position {self.position}")
                return self.__new_token(tokentype.ILLEGAL, self.source[start_pos:self.position])

            output += self.source[self.position]
            self.__read_char()

            if self.current_char is None:
                break
            
        if dot_count == 0:
            return self.__new_token(tokentype.INT, output)
        else:
            return self.__new_token(tokentype.FLOAT, float(output) )
        
    def __read_identifier(self) -> str:
        position = self.position 
        while self.current_char is not None and (self.__is_Letter(self.current_char) or self.current_char.isalnum()):
            self.__read_char()
        
        return self.source[position:self.position]
    def next_token(self) -> Token:
        token: Token = None

        self.__skip_whitespace()

        match self.current_char:
            case '/':
                if self.__peek_char() == '/':
                    self.__read_char()
                    self.__read_char()
                    self.__skip_comment()
                    return self.next_token()
                else:
                    tok = self.__new_token(tokentype.SLASH, self.current_char)
            case '+':
                if self.__peek_char() == "=":
                    ch = self.current_char
                    self.__read_char()
                    tok = self.__new_token(tokentype.PLUS_EQ, ch + self.current_char)
                elif self.__peek_char() == "+":
                    ch = self.current_char
                    self.__read_char()
                    tok = self.__new_token(tokentype.PLUS_PLUS, ch + self.current_char)
                else:
                    tok = self.__new_token(tokentype.PLUS, self.current_char)

            case '-':
                if self.__peek_char() == ">" :
                    ch = self.current_char
                    self.__read_char()
                    tok = self.__new_token(tokentype.ARROW, ch + self.current_char)
                elif self.__peek_char() == "=" :
                    ch = self.current_char
                    self.__read_char()
                    tok = self.__new_token(tokentype.MINUS_EQ, ch + self.current_char)
                elif self.__peek_char() == "-" :
                    ch = self.current_char
                    self.__read_char()
                    tok = self.__new_token(tokentype.MINUS_MINUS, ch + self.current_char)
                else:
                    tok = self.__new_token(tokentype.MINUS, self.current_char)
            case '*':
                if self.__peek_char() == "=" :
                    ch = self.current_char
                    self.__read_char()
                    tok = self.__new_token(tokentype.MUL_EQ, ch + self.current_char)
                else:
                    tok = self.__new_token(tokentype.ASTERISK, self.current_char)
            case '/':
                if self.__peek_char() == "=" :
                    ch = self.current_char
                    self.__read_char()
                    tok = self.__new_token(tokentype.DIV_EQ, ch + self.current_char)
                else:
                    tok = self.__new_token(tokentype.SLASH, self.current_char)
            case '^':
                tok = self.__new_token(tokentype.POW, self.current_char)
            case '%':
                tok = self.__new_token(tokentype.MODULUS, self.current_char)
            case '<':
                if self.__peek_char() == '=':
                    ch = self.current_char
                    self.__read_char()
                    tok = self.__new_token(tokentype.LT_EQ, ch + self.current_char)
                else:
                    tok = self.__new_token(tokentype.Lt,  self.current_char)
            case '>':
                if self.__peek_char() == '=':
                    ch = self.current_char
                    self.__read_char()
                    tok = self.__new_token(tokentype.GT_EQ, ch + self.current_char)
                else:
                    tok = self.__new_token(tokentype.GT,  self.current_char)
            case '=':
                if self.__peek_char() == '=':
                    ch = self.current_char
                    self.__read_char()
                    tok = self.__new_token(tokentype.EQ_EQ, ch + self.current_char)
                else:
                    tok = self.__new_token(tokentype.EQ,  self.current_char)
            case '!':
                if self.__peek_char() == '=':
                    ch = self.current_char
                    self.__read_char()
                    tok = self.__new_token(tokentype.NOT_EQ, ch + self.current_char)
                else:
                    tok = self.__new_token(tokentype.BANG,  self.current_char)    
            case ':':
                tok = self.__new_token(tokentype.COLON, self.current_char)
            case '.':
                tok = self.__new_token(tokentype.DOT, self.current_char)
            case ',':
                tok = self.__new_token(tokentype.COMMA, self.current_char)
            case '"':
                tok = self.__new_token(tokentype.STRING, self.__read_string())
            case ')':
                tok = self.__new_token(tokentype.RPAREN, self.current_char)
            case '(':
                tok = self.__new_token(tokentype.LPAREN, self.current_char)
            case '{':
                tok = self.__new_token(tokentype.LBRACE, self.current_char)
            case '}':
                tok = self.__new_token(tokentype.RBRACE, self.current_char)
            case ';':
                tok = self.__new_token(tokentype.SEMICOLON, self.current_char)
            case None:
                tok = self.__new_token(tokentype.EOF, "")
            case '[':
                tok = self.__new_token(tokentype.LBRACKET, self.current_char)
            case ']':
                tok = self.__new_token(tokentype.RBRACKET, self.current_char)
            case '&':
                if self.__peek_char() == '&':
                    self.__read_char()
                    tok = self.__new_token(tokentype.AND, "&&")
                else:
                    tok = self.__new_token(tokentype.ILLEGAL, self.current_char)
            case '|':
                if self.__peek_char() == '|':
                    self.__read_char()
                    tok = self.__new_token(tokentype.OR, "||")
                else:
                    tok = self.__new_token(tokentype.ILLEGAL, self.current_char)
            case _:
                if self.__is_Letter(self.current_char):
                    literal: str = self.__read_identifier()
                    tt: tokentype = lookup_indent(literal)
                    tok = self.__new_token(tt=tt, literal=literal)
                    return tok
                elif self.__is_digit(self.current_char):
                    tok = self.__read_number()
                    return tok
                else:
                    tok = self.__new_token(tokentype.ILLEGAL, self.current_char)

        self.__read_char()
        return tok

    def __read_string(self) -> str:
        position: str = self.position + 1
        while True:
            self.__read_char()
            if self.current_char == '"' or self.current_char is None:
                break
        return self.source[position:self.position]