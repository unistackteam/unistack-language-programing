from abc import ABC, abstractmethod
from enum import Enum

class NodeType(Enum):
    program = "program"
    expression_statement = "expression_statement" 
    Letstatement = "Letstatement"
    functionstatement = "functionstatement"
    blockstatement = "blocktstatement"
    returnstatement = "return statement"
    assingstatement = "assingstatement"
    ifstatement = "ifstatement"
    WHILEstatement = "whilestatement"
    breakstatement = "breakstatement"
    continuestatement = "continuestatement"
    forstatement = "forstatement"
    forin_statement = "forin_statement"
    trycatch_statement = "trycatch_statement"
    importstatement = "importstatement"
    externfunctionstatement = "externfunctionstatement"
    structdeclaration = "structdeclaration"

    in_fix_expression = "infix_expression"
    callexpression = "callexpression"
    prefixexpression = "prefixexpression"
    postfixexpression = "postfixexpression"

    integerliteral = "integerliteral"
    floatliteral = "floatliteral"
    IdentifierLiteral = "Identifierliteral"
    booleanLiteral = "booleanLiteral"
    stringLiteral = "stringLiteral"
    nullLiteral = "nullLiteral"

    functionparameter = "functionparameter"

    arrayliteral = "arrayliteral"
    arrayindexexpression = "arrayindexexpression"
    structliteral = "structliteral"
    memberexpression = "memberexpression"


class Node(ABC):
    @abstractmethod

    def type(self) -> NodeType:
        pass

    @abstractmethod
    def json(self) -> dict:
        pass

class statement(Node):
    pass

class expression(Node):
    pass

class program(Node):
    def __init__(self) -> None:
        self.statements: list[statement] = []

    def type(self) -> NodeType:
        return NodeType.program
    
    def json(self) -> dict:
        return {
            "type": self.type().value,
            "statements": [{ stmt.type().value: stmt.json() } for stmt in self.statements] 
        }

class functionparameter(expression):
    def __init__(self,name: str, value_type: str = None) -> None:
        self.name = name
        self.value_type = value_type

    def type(self) -> NodeType:
        return NodeType.functionparameter
    
    def json(self) -> dict:
        return {
            "type": self.type().value,
            "name": self.name,
            "value_type": self.value_type
        }

class arrayliteral(expression):
    def __init__(self, elements: list[expression] = None) -> None:
        self.elements = elements if elements is not None else []
    
    def type(self) -> NodeType:
        return NodeType.arrayliteral
    
    def json(self) -> dict:
        return {
            "type": self.type().value,
            "elements": [elem.json() for elem in self.elements]
        }

class arrayindexexpression(expression):
    def __init__(self, array: expression = None, index: expression = None) -> None:
        self.array = array
        self.index = index
    
    def type(self) -> NodeType:
        return NodeType.arrayindexexpression
    
    def json(self) -> dict:
        return {
            "type": self.type().value,
            "array": self.array.json(),
            "index": self.index.json()
        }

class structliteral(expression):
    def __init__(self, name: str, fields: list[tuple[str, expression]] = None) -> None:
        self.name = name
        self.fields = fields if fields is not None else []

    def type(self) -> NodeType:
        return NodeType.structliteral

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "name": self.name,
            "fields": [{"name": name, "value": value.json()} for name, value in self.fields],
        }

class memberexpression(expression):
    def __init__(self, left_node: expression, member: str) -> None:
        self.left_node = left_node
        self.member = member

    def type(self) -> NodeType:
        return NodeType.memberexpression

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "left_node": self.left_node.json(),
            "member": self.member,
        }
class expression_statement(statement):
    def __init__(self, expr: expression = None) -> None:
        self.expr: expression = expr

    def type(self) -> NodeType:
        return NodeType.expression_statement 

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "expr": self.expr.json()
        }


class Letstatement(statement):
    def __init__(self, name: expression = None, value: expression = None, value_type: str = None) -> None:
        self.name = name
        self.value = value
        self.value_type = value_type

    def type(self) -> NodeType:
        return NodeType.Letstatement

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "name": self.name.json(),
            "value": self.value.json(),
            "value_type": self.value_type
        }        

class blocktstatement(statement):
    def __init__(self, statements: list[statement] = None) -> None:
        self.statements = statements if statements is not None else []
    def type(self) -> NodeType:
        return NodeType.blockstatement

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "statement": [stmt.json() for stmt in self.statements]
        }        

class returnstatement(statement):
    def __init__(self, return_value: expression = None) -> None:
        self.return_value = return_value
    def type(self) -> NodeType:
        return NodeType.returnstatement

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "return_value": self.return_value.json()
        } 

class functionstatement(statement):
    def __init__(
        self,
        parameters: list = None,
        body: blocktstatement = None,
        name=None,
        return_type: str = None,
        exported: bool = False,
        is_prototype: bool = False,
    ):
        self.parameters = parameters if parameters is not None else []
        self.body = body
        self.name = name
        self.returt_type = return_type
        self.exported = exported
        self.is_prototype = is_prototype

    def type(self) -> NodeType:
        return NodeType.functionstatement
    
    def json(self) -> dict:
        return {
            "type": self.type().value,
            "name": self.name.json(),
            "return_type": self.returt_type,
            "exported": self.exported,
            "is_prototype": self.is_prototype,
            "parameters": [p.json() for p in self.parameters],
            "body": self.body.json() if self.body is not None else None
        }

class assingstatement(statement):
    def __init__(self, ident: expression = None, operator: str = "", right_value: expression = None) -> None:
        self.ident = ident
        self.operator = operator
        self.right_value = right_value

    def type(self) -> NodeType:
        return NodeType.assingstatement

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "ident": self.ident.json(),
            "right_value": self.right_value.json()
        }

class ifstatement(statement):
    def __init__(self, condition: expression = None, consesquence: blocktstatement = None, alternative: blocktstatement = None) -> None:
        self.condition = condition
        self.consesquence = consesquence
        self.alternative = alternative

    def type(self) -> NodeType:
        return NodeType.ifstatement

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "condition": self.condition.json(),
            "consesquence": self.consesquence.json(),
            "alternative": self.alternative.json() if self.alternative is not None else None
        }

class WHILEstatement(statement):
    def __init__(self, condition: expression, body: blocktstatement = None) -> None:
        self.condition = condition
        self.body = body

    def type(self) -> NodeType:
        return NodeType.WHILEstatement

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "condition": self.condition.json(),
            "body": self. body.json()
        }

class breakstatement(statement):
    def __init__(self) -> None:
        pass

    def type(self) -> NodeType:
        return NodeType.breakstatement

    def json(self) -> dict:
        return {
            "type": self.type().value,
        }

class continuestatement(statement):
    def __init__(self) -> None:
        pass

    def type(self) -> NodeType:
        return NodeType.continuestatement

    def json(self) -> dict:
        return {
            "type": self.type().value,
        }

class forstatements(statement):
    def __init__(self, var_declaration: Letstatement = None, condition: expression = None, action: expression = None, body: blocktstatement = None) -> None: 
        self.var_declaration = var_declaration
        self.condition = condition
        self.action = action
        self.body = body

    def type(self) -> NodeType:
        return NodeType.forstatement

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "var_declaration": self.var_declaration.json(),
            "condition": self.condition.json(),
            "action": self.action.json(),
            "body": self.body.json()
        }

class forin_statement(statement):
    def __init__(
        self,
        variable_name: str,
        iterable: expression,
        body: blocktstatement,
    ) -> None:
        self.variable_name = variable_name
        self.iterable = iterable
        self.body = body

    def type(self) -> NodeType:
        return NodeType.forin_statement

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "variable_name": self.variable_name,
            "iterable": self.iterable.json(),
            "body": self.body.json(),
        }

class trycatch_statement(statement):
    def __init__(
        self,
        expression_value: expression,
        error_name: str,
        catch_body: blocktstatement,
    ) -> None:
        self.expression_value = expression_value
        self.error_name = error_name
        self.catch_body = catch_body

    def type(self) -> NodeType:
        return NodeType.trycatch_statement

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "expression": self.expression_value.json(),
            "error_name": self.error_name,
            "catch_body": self.catch_body.json(),
        }

class importstatement(statement):
    def __init__(self, file_path: str) -> None:
        self.file_path = file_path

    def type(self) -> NodeType:
        return NodeType.importstatement

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "module_name": self.file_path
        }

class externfunctionstatement(statement):
    def __init__(
        self,
        library_path: str,
        name: str,
        parameters: list[functionparameter],
        return_type: str,
    ) -> None:
        self.library_path = library_path
        self.name = name
        self.parameters = parameters
        self.return_type = return_type

    def type(self) -> NodeType:
        return NodeType.externfunctionstatement

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "library_path": self.library_path,
            "name": self.name,
            "parameters": [parameter.json() for parameter in self.parameters],
            "return_type": self.return_type,
        }

class structdeclaration(statement):
    def __init__(self, name: str, fields: list[tuple[str, str]]) -> None:
        self.name = name
        self.fields = fields

    def type(self) -> NodeType:
        return NodeType.structdeclaration

    def json(self) -> dict:
        return {
            "type": self.type().value,
            "name": self.name,
            "fields": [{"name": name, "field_type": field_type} for name, field_type in self.fields],
        }
    
#endregion

class infix_expression(expression):
    def __init__(self, left_node: expression, operator: str, right_node: expression = None) -> None:
        self.left_node: expression = left_node
        self.operator: str = operator
        self.right_node: expression = right_node

    def type(self) -> NodeType:
        return NodeType.in_fix_expression
    
    def json(self) -> dict:
        return {
            "type": self.type().value,
            "left_node": self.left_node.json(),
            "operator": self.operator,
            "right_node": self.right_node.json()
        }

class callexpression(expression):
    def __init__(self, function: expression = None, argument: list[expression] = None) -> None:
        self.function = function
        self.argument = argument


    def type(self) -> NodeType:
        return NodeType.callexpression
    
    def json(self) -> dict:
        return {
            "type": self.type().value,
            "function": self.function.json(),
            "argument": [arg.json() for arg in self.argument]
        }

class prefixexpression(expression):
    def __init__(self, operator: str, right_node: expression = None) -> None:
        self.operator = operator
        self.right_node = right_node


    def type(self) -> NodeType:
        return NodeType.prefixexpression
    
    def json(self) -> dict:
        return {
            "type": self.type().value,
            "operator": self.operator,
            "right_node": self.right_node.json()
        }

class postfixexpression(expression):
    def __init__(self,  left_node: expression, operator: str) -> None:
        self.operator = operator
        self.left_node = left_node


    def type(self) -> NodeType:
        return NodeType.postfixexpression
    
    def json(self) -> dict:
        return {
            "type": self.type().value,
            "operator": self.operator,
            "left_node": self.left_node.json()
        }
    
#endregion
class integerliteral(expression):
    def __init__(self, value: float = None) -> None:
        self.value: float = value

    def type(self) -> NodeType:
        return NodeType.integerliteral
    
    def json(self) -> dict:
        return {
            "type": self.type().value,
            "value": self.value
        }
    
class floatliteral(expression):
    def __init__(self, value: float = None) -> None:
        self.value: float = value

    def type(self) -> NodeType:
        return NodeType.floatliteral
    
    def json(self) -> dict:
        return {
            "type": self.type().value,
            "value": self.value
        }
    
class Identifierliteral(expression):
    def __init__(self, value: str = None) -> None:
        self.value: str = value

    def type(self) -> NodeType:
        return NodeType.IdentifierLiteral
    
    def json(self) -> dict:
        return {
            "type": self.type().value,
            "value": self.value
        }

class booleanLiteral(expression):
    def __init__(self, value: bool = None) -> None:
            self.value: bool = value
    
    def type(self) -> NodeType:
        return NodeType.booleanLiteral
    
    def json(self) -> dict:
        return {
            "type": self.type().value,
            "value": self.value
        }
    
class stringLiteral(expression):
    def __init__(self, value: str = None) -> None:
            self.value: str = value
    
    def type(self) -> NodeType:
        return NodeType.stringLiteral
    
    def json(self) -> dict:
        return {
            "type": self.type().value,
            "value": self.value
        }

class nullLiteral(expression):
    def type(self) -> NodeType:
        return NodeType.nullLiteral

    def json(self) -> dict:
        return {"type": self.type().value}
