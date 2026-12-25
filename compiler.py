import traceback
from pathlib import Path
from llvmlite import ir
import os
import sys
import struct as pystruct

from AST import Node, NodeType, program, expression
from AST import expression_statement, Letstatement, blocktstatement, functionstatement, returnstatement, assingstatement, ifstatement, arrayliteral, arrayindexexpression, structdeclaration, structliteral, memberexpression
from AST import WHILEstatement, breakstatement, continuestatement, forstatements, forin_statement, trycatch_statement, importstatement, externfunctionstatement
from AST import infix_expression, callexpression, prefixexpression, postfixexpression
from AST import integerliteral, floatliteral, Identifierliteral, booleanLiteral, stringLiteral, nullLiteral
from AST import functionparameter

from environment import environment

from lexer import Lexer
from parser import parser
from tokens import BUILTIN_ALIASES, TYPE_ALIASES

class compiler:
    def __init__(self) -> None:
        self.type_map: dict[str, ir.Type] = {
            'int': ir.IntType(32),
            'i8': ir.IntType(8),
            'i32': ir.IntType(32),
            'i64': ir.IntType(64),
            'عدد8': ir.IntType(8),
            'عدد32': ir.IntType(32),
            'عدد64': ir.IntType(64),
            'number': ir.IntType(32),
            'عدد': ir.IntType(32),
            'رقم': ir.IntType(32),
            'float': ir.FloatType(),
            'f32': ir.FloatType(),
            'f64': ir.DoubleType(),
            'عشري32': ir.FloatType(),
            'عشري64': ir.DoubleType(),
            'عشري': ir.FloatType(),
            'bool': ir.IntType(1),
            'boolean': ir.IntType(1),
            'منطقي': ir.IntType(1),
            'str': ir.PointerType(ir.IntType(8)),
            'cstring': ir.PointerType(ir.IntType(8)),
            'pointer': ir.PointerType(ir.IntType(8)),
            'مؤشر': ir.PointerType(ir.IntType(8)),
            'مؤشر_نصي': ir.PointerType(ir.IntType(8)),
            'string': ir.PointerType(ir.IntType(8)),
            'نص': ir.PointerType(ir.IntType(8)),
            'void': ir.VoidType(),
            'فارغ': ir.VoidType(),
            'array': ir.PointerType(ir.IntType(8)),
            'table': ir.PointerType(ir.IntType(8)),
            'مصفوفة': ir.PointerType(ir.IntType(8)),
            'file': ir.PointerType(ir.IntType(8)),
            'FILE': ir.PointerType(ir.IntType(8)),
            'ملف': ir.PointerType(ir.IntType(8)),
        }   

        self.module: ir.Module = ir.Module('main')
        self.value_type = ir.LiteralStructType(
            [
                ir.IntType(32),
                ir.IntType(32),
                ir.IntType(64),
                ir.DoubleType(),
                ir.PointerType(ir.IntType(8)),
            ]
        )
        self.list_llvm_type = self.module.context.get_identified_type("unistack.List")
        self.map_llvm_type = self.module.context.get_identified_type("unistack.Map")
        self.object_llvm_type = self.module.context.get_identified_type("unistack.Object")
        self.list_pointer_type = ir.PointerType(self.list_llvm_type)
        self.map_pointer_type = ir.PointerType(self.map_llvm_type)
        self.object_pointer_type = ir.PointerType(self.object_llvm_type)
        self.callback_type = ir.FunctionType(
            self.value_type, [self.value_type]
        ).as_pointer()
        self.type_map.update(
            {
                'value': self.value_type,
                'list': self.list_pointer_type,
                'قائمة': self.list_pointer_type,
                'map': self.map_pointer_type,
                'object': self.object_pointer_type,
                'callback': self.callback_type,
                'function': self.callback_type,
                'result': self.value_type,
                'Result': self.value_type,
                'نتيجة': self.value_type,
                'table': self.map_pointer_type,
                'جدول': self.map_pointer_type,
                'مصفوفة': self.list_pointer_type,
            }
        )
        self.needs_runtime = False

        self.builder: ir.IRBuilder = ir.IRBuilder()

        self.counter = 0

        self.env: environment = environment()

        self.errors: list[str] = []
        self.struct_fields: dict[str, list[tuple[str, ir.Type]]] = {}
        self.native_libraries: set[str] = set()
        self.native_function_names: set[str] = set()
        self.exported_functions: set[str] = set()
        self.imported_modules: dict[str, set[str]] = {}
        self.native_library_directory = Path.cwd()

        self.__initialize_builtint()

        self.breakpoints:  list[ir.Block] = []
        self.continues: list[ir.Block] = []

        self.library_path = self.resolve_library_root()

        self.global_parsed_pallets: dict[str, program] = {}


    def __initialize_builtint(self) -> None:
        def __init_print() -> ir.Function:
            fnty: ir.FunctionType = ir.FunctionType(
                self.type_map['int'],
                [ir.IntType(8).as_pointer()],
                var_arg=True
            )
            return ir.Function(self.module, fnty, 'printf')

        print_func = __init_print()

        self.env.define('print', print_func, self.type_map['int'])
        self.env.define('اطبع', print_func, self.type_map['int'])
        
        
        def __init_system() -> ir.Function:
            fnty: ir.FunctionType = ir.FunctionType(
                self.type_map['int'],
                [ir.IntType(8).as_pointer()],
                var_arg=True
            )
            return ir.Function(self.module, fnty, 'system')

        system_func = __init_system()
        self.env.define('system', system_func, self.type_map['int'])
        self.env.define('نظام', system_func, self.type_map['int'])

        sprintf_type = ir.FunctionType(
            ir.IntType(32),
            [ir.PointerType(ir.IntType(8)), ir.PointerType(ir.IntType(8))],
            var_arg=True
        )
        
        sprintf_func = ir.Function(self.module, sprintf_type, name="sprintf")
        self.env.define('sprint', sprintf_func, self.type_map['int'])
        self.env.define('نسق', sprintf_func, self.type_map['int'])

        char_pointer = ir.PointerType(ir.IntType(8))
        int_type = self.type_map['int']
        size_type = ir.IntType(64)

        def declare_c_function(name: str, return_type: ir.Type, parameter_types: list[ir.Type]) -> None:
            function_type = ir.FunctionType(return_type, parameter_types)
            function = ir.Function(self.module, function_type, name=name)
            self.env.define(name, function, return_type)

        declare_c_function('fopen', char_pointer, [char_pointer, char_pointer])
        declare_c_function('fclose', int_type, [char_pointer])
        c_long_type = ir.IntType(32 if os.name == 'nt' else 64)
        self.fseek_function = ir.Function(
            self.module,
            ir.FunctionType(int_type, [char_pointer, c_long_type, int_type]),
            name='fseek',
        )
        self.ftell_function = ir.Function(
            self.module,
            ir.FunctionType(c_long_type, [char_pointer]),
            name='ftell',
        )
        declare_c_function('fputs', int_type, [char_pointer, char_pointer])
        declare_c_function('fgets', char_pointer, [char_pointer, int_type, char_pointer])
        declare_c_function('fread', size_type, [char_pointer, size_type, size_type, char_pointer])
        declare_c_function('fwrite', size_type, [char_pointer, size_type, size_type, char_pointer])
        declare_c_function('fgetc', int_type, [char_pointer])
        declare_c_function('fputc', int_type, [int_type, char_pointer])
        declare_c_function('fflush', int_type, [char_pointer])
        declare_c_function('feof', int_type, [char_pointer])
        declare_c_function('malloc', char_pointer, [size_type])
        declare_c_function('free', ir.VoidType(), [char_pointer])
        declare_c_function('puts', int_type, [char_pointer])
        self.strlen_function = ir.Function(
            self.module,
            ir.FunctionType(size_type, [char_pointer]),
            name='strlen',
        )
        self.strcmp_function = ir.Function(
            self.module,
            ir.FunctionType(int_type, [char_pointer, char_pointer]),
            name='strcmp',
        )
        self.strstr_function = ir.Function(
            self.module,
            ir.FunctionType(char_pointer, [char_pointer, char_pointer]),
            name='strstr',
        )
        self.memcpy_function = ir.Function(
            self.module,
            ir.FunctionType(char_pointer, [char_pointer, char_pointer, size_type]),
            name='memcpy',
        )
        value_pointer = ir.PointerType(self.value_type)
        runtime_signature = {
            'uni_list_new': (char_pointer, []),
            'uni_list_push': (int_type, [char_pointer, value_pointer]),
            'uni_list_pop': (int_type, [char_pointer, value_pointer]),
            'uni_list_get': (int_type, [char_pointer, size_type, value_pointer]),
            'uni_list_set': (int_type, [char_pointer, size_type, value_pointer]),
            'uni_list_length': (size_type, [char_pointer]),
            'uni_map_new': (char_pointer, []),
            'uni_map_set': (int_type, [char_pointer, char_pointer, value_pointer]),
            'uni_map_get': (int_type, [char_pointer, char_pointer, value_pointer]),
            'uni_map_has': (int_type, [char_pointer, char_pointer]),
            'uni_map_length': (size_type, [char_pointer]),
            'uni_map_key_at': (char_pointer, [char_pointer, size_type]),
            'uni_object_new': (char_pointer, []),
            'uni_object_set': (int_type, [char_pointer, char_pointer, value_pointer]),
            'uni_object_get': (int_type, [char_pointer, char_pointer, value_pointer]),
            'uni_object_set_parent': (int_type, [char_pointer, char_pointer]),
            'uni_object_add_child': (int_type, [char_pointer, char_pointer, char_pointer]),
            'uni_free': (ir.VoidType(), [char_pointer]),
            'uni_value_to_string': (char_pointer, [value_pointer]),
            'uni_value_type_name': (char_pointer, [value_pointer]),
            'uni_json_encode': (char_pointer, [value_pointer]),
            'uni_json_decode': (int_type, [char_pointer, value_pointer]),
            'uni_result_new': (char_pointer, [int_type, value_pointer]),
            'uni_result_is_ok': (int_type, [value_pointer]),
            'uni_result_unwrap': (int_type, [value_pointer, value_pointer]),
            'uni_value_binary': (
                int_type,
                [int_type, value_pointer, value_pointer, value_pointer],
            ),
            'uni_error_clear': (ir.VoidType(), []),
            'uni_error_has': (int_type, []),
            'uni_error_get': (char_pointer, []),
            'uni_error_take': (char_pointer, []),
            'uni_error_set': (ir.VoidType(), [char_pointer]),
            'uni_runtime_shutdown': (ir.VoidType(), []),
            'uni_utf8_slice': (char_pointer, [char_pointer, size_type, size_type]),
        }
        self.runtime_functions: dict[str, ir.Function] = {}
        for runtime_name, (return_type, parameter_types) in runtime_signature.items():
            self.runtime_functions[runtime_name] = ir.Function(
                self.module,
                ir.FunctionType(return_type, parameter_types),
                name=runtime_name,
            )
        self.math_functions = {
            name: ir.Function(
                self.module,
                ir.FunctionType(ir.DoubleType(), [ir.DoubleType()]),
                name=name,
            )
            for name in ('round', 'floor', 'ceil')
        }
        self.string_concat_function = self.__create_string_concat(char_pointer, size_type)
        self.utf8_length_function = self.__create_utf8_length(char_pointer, int_type)
        self.utf8_char_at_function = self.__create_utf8_char_at(char_pointer, int_type)
        # This helper is only needed by read_file(). Building it for every
        # module made MCJIT fail even when the source never used file I/O.
        self.read_file_function = None
        
        def __init_booleans() -> tuple[ir.GlobalVariable,ir.GlobalVariable]:
            bool_type: ir.Type = self.type_map['bool']

            true_var = ir.GlobalVariable(self.module, bool_type, 'true')
            true_var.initializer = ir.Constant(bool_type, 1)
            true_var.global_constant = True

            False_var = ir.GlobalVariable(self.module, bool_type, 'false')
            False_var.initializer = ir.Constant(bool_type, 0)
            False_var.global_constant = True

            return true_var, False_var

        true_var, False_var = __init_booleans()
        self.env.define('true', true_var, true_var.type)
        self.env.define('false', False_var, False_var.type)

    def __create_string_concat(
        self,
        char_pointer: ir.PointerType,
        size_type: ir.IntType,
    ) -> ir.Function:
        function_type = ir.FunctionType(char_pointer, [char_pointer, char_pointer])
        function = ir.Function(self.module, function_type, name='__unistack_concat')
        function.linkage = 'internal'
        entry = function.append_basic_block('entry')
        builder = ir.IRBuilder(entry)
        left, right = function.args
        left_length = builder.call(self.strlen_function, [left])
        right_length = builder.call(self.strlen_function, [right])
        total_length = builder.add(left_length, right_length)
        allocation_size = builder.add(total_length, ir.Constant(size_type, 1))
        result = builder.call(self.env.lookup('malloc')[0], [allocation_size])
        builder.call(self.memcpy_function, [result, left, left_length])
        right_destination = builder.gep(result, [left_length])
        builder.call(self.memcpy_function, [right_destination, right, right_length])
        terminator = builder.gep(result, [total_length])
        builder.store(ir.Constant(ir.IntType(8), 0), terminator)
        builder.ret(result)
        return function

    def __create_utf8_length(
        self,
        char_pointer: ir.PointerType,
        int_type: ir.IntType,
    ) -> ir.Function:
        function = ir.Function(
            self.module,
            ir.FunctionType(int_type, [char_pointer]),
            name='__unistack_utf8_length',
        )
        function.linkage = 'internal'
        entry = function.append_basic_block('entry')
        loop = function.append_basic_block('loop')
        count_check = function.append_basic_block('count_check')
        increment = function.append_basic_block('increment')
        advance = function.append_basic_block('advance')
        done = function.append_basic_block('done')
        builder = ir.IRBuilder(entry)
        cursor = builder.alloca(char_pointer)
        count = builder.alloca(int_type)
        builder.store(function.args[0], cursor)
        builder.store(ir.Constant(int_type, 0), count)
        builder.branch(loop)

        builder.position_at_end(loop)
        current = builder.load(cursor)
        byte = builder.load(current)
        is_end = builder.icmp_unsigned('==', byte, ir.Constant(ir.IntType(8), 0))
        builder.cbranch(is_end, done, count_check)

        builder.position_at_end(count_check)
        leading_bits = builder.and_(byte, ir.Constant(ir.IntType(8), 0xC0))
        is_continuation = builder.icmp_unsigned(
            '==', leading_bits, ir.Constant(ir.IntType(8), 0x80)
        )
        builder.cbranch(is_continuation, advance, increment)

        builder.position_at_end(increment)
        builder.store(builder.add(builder.load(count), ir.Constant(int_type, 1)), count)
        builder.branch(advance)

        builder.position_at_end(advance)
        next_character = builder.gep(builder.load(cursor), [ir.Constant(int_type, 1)])
        builder.store(next_character, cursor)
        builder.branch(loop)

        builder.position_at_end(done)
        builder.ret(builder.load(count))
        return function

    def __create_utf8_char_at(
        self,
        char_pointer: ir.PointerType,
        int_type: ir.IntType,
    ) -> ir.Function:
        function = ir.Function(
            self.module,
            ir.FunctionType(int_type, [char_pointer, int_type]),
            name='__unistack_char_at',
        )
        function.linkage = 'internal'
        entry = function.append_basic_block('entry')
        loop = function.append_basic_block('loop')
        check = function.append_basic_block('check')
        count_check = function.append_basic_block('count_check')
        advance = function.append_basic_block('advance')
        target = function.append_basic_block('target')
        dispatch = function.append_basic_block('dispatch')
        check_two = function.append_basic_block('check_two')
        check_three = function.append_basic_block('check_three')
        check_four = function.append_basic_block('check_four')
        ascii_character = function.append_basic_block('ascii_character')
        decode_two = function.append_basic_block('decode_two')
        decode_three = function.append_basic_block('decode_three')
        decode_four = function.append_basic_block('decode_four')
        invalid = function.append_basic_block('invalid')
        done = function.append_basic_block('done')
        builder = ir.IRBuilder(entry)
        cursor = builder.alloca(char_pointer)
        remaining = builder.alloca(int_type)
        result = builder.alloca(int_type)
        builder.store(function.args[0], cursor)
        builder.store(function.args[1], remaining)
        is_negative = builder.icmp_signed('<', function.args[1], ir.Constant(int_type, 0))
        is_null_ptr = builder.icmp_unsigned(
            '==', function.args[0], ir.Constant(char_pointer, None)
        )
        is_bad = builder.or_(is_negative, is_null_ptr)
        builder.cbranch(is_bad, invalid, loop)

        builder.position_at_end(loop)
        current_pointer = builder.load(cursor)
        current_byte = builder.load(current_pointer)
        is_end = builder.icmp_unsigned('==', current_byte, ir.Constant(ir.IntType(8), 0))
        builder.cbranch(is_end, invalid, check)

        builder.position_at_end(check)
        leading_bits = builder.and_(current_byte, ir.Constant(ir.IntType(8), 0xC0))
        is_continuation = builder.icmp_unsigned(
            '==', leading_bits, ir.Constant(ir.IntType(8), 0x80)
        )
        builder.cbranch(is_continuation, advance, count_check)

        builder.position_at_end(count_check)
        remaining_index = builder.load(remaining)
        is_target = builder.icmp_signed('==', remaining_index, ir.Constant(int_type, 0))
        builder.cbranch(is_target, target, advance)

        builder.position_at_end(target)
        first = builder.zext(builder.load(builder.load(cursor)), int_type)
        is_ascii = builder.icmp_unsigned('<', first, ir.Constant(int_type, 0x80))
        builder.cbranch(is_ascii, ascii_character, dispatch)

        builder.position_at_end(advance)
        current_byte_pointer = builder.load(cursor)
        current_byte_value = builder.load(current_byte_pointer)
        current_leading_bits = builder.and_(
            current_byte_value, ir.Constant(ir.IntType(8), 0xC0)
        )
        current_is_continuation = builder.icmp_unsigned(
            '==', current_leading_bits, ir.Constant(ir.IntType(8), 0x80)
        )
        old_index = builder.load(remaining)
        decremented = builder.sub(old_index, ir.Constant(int_type, 1))
        next_index = builder.select(current_is_continuation, old_index, decremented)
        builder.store(next_index, remaining)
        next_pointer = builder.gep(current_byte_pointer, [ir.Constant(int_type, 1)])
        builder.store(next_pointer, cursor)
        builder.branch(loop)

        builder.position_at_end(dispatch)
        builder.branch(check_two)

        builder.position_at_end(ascii_character)
        builder.store(first, result)
        builder.branch(done)

        builder.position_at_end(check_two)
        two_byte_prefix = builder.and_(first, ir.Constant(int_type, 0xE0))
        is_two_byte = builder.icmp_unsigned(
            '==', two_byte_prefix, ir.Constant(int_type, 0xC0)
        )
        builder.cbranch(is_two_byte, decode_two, check_three)

        builder.position_at_end(check_three)
        three_byte_prefix = builder.and_(first, ir.Constant(int_type, 0xF0))
        is_three_byte = builder.icmp_unsigned(
            '==', three_byte_prefix, ir.Constant(int_type, 0xE0)
        )
        builder.cbranch(is_three_byte, decode_three, check_four)

        builder.position_at_end(check_four)
        four_byte_prefix = builder.and_(first, ir.Constant(int_type, 0xF8))
        is_four_byte = builder.icmp_unsigned(
            '==', four_byte_prefix, ir.Constant(int_type, 0xF0)
        )
        builder.cbranch(is_four_byte, decode_four, invalid)

        builder.position_at_end(decode_two)
        second_pointer = builder.gep(builder.load(cursor), [ir.Constant(int_type, 1)])
        second = builder.zext(builder.load(second_pointer), int_type)
        decoded_two = builder.or_(
            builder.shl(builder.and_(first, ir.Constant(int_type, 0x1F)), ir.Constant(int_type, 6)),
            builder.and_(second, ir.Constant(int_type, 0x3F)),
        )
        builder.store(decoded_two, result)
        builder.branch(done)

        builder.position_at_end(decode_three)
        second_pointer = builder.gep(builder.load(cursor), [ir.Constant(int_type, 1)])
        third_pointer = builder.gep(builder.load(cursor), [ir.Constant(int_type, 2)])
        second = builder.zext(builder.load(second_pointer), int_type)
        third = builder.zext(builder.load(third_pointer), int_type)
        decoded_three = builder.or_(
            builder.or_(
                builder.shl(builder.and_(first, ir.Constant(int_type, 0x0F)), ir.Constant(int_type, 12)),
                builder.shl(builder.and_(second, ir.Constant(int_type, 0x3F)), ir.Constant(int_type, 6)),
            ),
            builder.and_(third, ir.Constant(int_type, 0x3F)),
        )
        builder.store(decoded_three, result)
        builder.branch(done)

        builder.position_at_end(decode_four)
        second_pointer = builder.gep(builder.load(cursor), [ir.Constant(int_type, 1)])
        third_pointer = builder.gep(builder.load(cursor), [ir.Constant(int_type, 2)])
        fourth_pointer = builder.gep(builder.load(cursor), [ir.Constant(int_type, 3)])
        second = builder.zext(builder.load(second_pointer), int_type)
        third = builder.zext(builder.load(third_pointer), int_type)
        fourth = builder.zext(builder.load(fourth_pointer), int_type)
        decoded_four = builder.or_(
            builder.or_(
                builder.shl(builder.and_(first, ir.Constant(int_type, 0x07)), ir.Constant(int_type, 18)),
                builder.shl(builder.and_(second, ir.Constant(int_type, 0x3F)), ir.Constant(int_type, 12)),
            ),
            builder.or_(
                builder.shl(builder.and_(third, ir.Constant(int_type, 0x3F)), ir.Constant(int_type, 6)),
                builder.and_(fourth, ir.Constant(int_type, 0x3F)),
            ),
        )
        builder.store(decoded_four, result)
        builder.branch(done)

        builder.position_at_end(invalid)
        builder.store(ir.Constant(int_type, -1), result)
        builder.branch(done)

        builder.position_at_end(done)
        builder.ret(builder.load(result))
        return function

    def __create_read_file(
        self,
        char_pointer: ir.PointerType,
        size_type: ir.IntType,
        int_type: ir.IntType,
        c_long_type: ir.IntType,
    ) -> ir.Function:
        function = ir.Function(
            self.module,
            ir.FunctionType(char_pointer, [char_pointer]),
            name='__unistack_read_file',
        )
        function.linkage = 'internal'
        entry = function.append_basic_block('entry')
        opened = function.append_basic_block('opened')
        positioned = function.append_basic_block('positioned')
        at_start = function.append_basic_block('at_start')
        allocated = function.append_basic_block('allocated')
        read_content = function.append_basic_block('read_content')
        failure_open = function.append_basic_block('failure_open')
        failure = function.append_basic_block('failure')
        builder = ir.IRBuilder(entry)
        mode_global, _ = self.__convert_string('rb')
        mode = builder.bitcast(mode_global, char_pointer)
        file_pointer = builder.call(
            self.env.lookup('fopen')[0], [function.args[0], mode]
        )
        is_open = builder.icmp_unsigned(
            '!=', file_pointer, ir.Constant(char_pointer, None)
        )
        builder.cbranch(is_open, opened, failure_open)

        builder.position_at_end(opened)
        seek_end = builder.call(
            self.fseek_function,
            [file_pointer, ir.Constant(c_long_type, 0), ir.Constant(int_type, 2)],
        )
        builder.cbranch(
            builder.icmp_signed('==', seek_end, ir.Constant(int_type, 0)),
            positioned,
            failure,
        )

        builder.position_at_end(positioned)
        file_size = builder.call(self.ftell_function, [file_pointer])
        has_valid_size = builder.icmp_signed(
            '>=', file_size, ir.Constant(c_long_type, 0)
        )
        builder.cbranch(has_valid_size, at_start, failure)

        builder.position_at_end(at_start)
        seek_start = builder.call(
            self.fseek_function,
            [file_pointer, ir.Constant(c_long_type, 0), ir.Constant(int_type, 0)],
        )
        builder.cbranch(
            builder.icmp_signed('==', seek_start, ir.Constant(int_type, 0)),
            allocated,
            failure,
        )

        builder.position_at_end(allocated)
        if c_long_type.width < size_type.width:
            file_size_wide = builder.sext(file_size, size_type)
        elif c_long_type.width > size_type.width:
            file_size_wide = builder.trunc(file_size, size_type)
        else:
            file_size_wide = file_size
        buffer = builder.call(
            self.env.lookup('malloc')[0],
            [builder.add(file_size_wide, ir.Constant(size_type, 1))],
        )
        has_buffer = builder.icmp_unsigned(
            '!=', buffer, ir.Constant(char_pointer, None)
        )
        builder.cbranch(has_buffer, read_content, failure)

        builder.position_at_end(read_content)
        bytes_read = builder.call(
            self.env.lookup('fread')[0],
            [
                buffer,
                ir.Constant(size_type, 1),
                file_size_wide,
                file_pointer,
            ],
        )
        terminator = builder.gep(buffer, [bytes_read])
        builder.store(ir.Constant(ir.IntType(8), 0), terminator)
        builder.call(self.env.lookup('fclose')[0], [file_pointer])
        builder.ret(buffer)

        builder.position_at_end(failure_open)
        error_message, _ = self.__convert_string("could not open file")
        builder.call(
            self.runtime_functions['uni_error_set'],
            [builder.bitcast(error_message, char_pointer)],
        )
        builder.ret(ir.Constant(char_pointer, None))

        builder.position_at_end(failure)
        builder.call(self.env.lookup('fclose')[0], [file_pointer])
        error_message, _ = self.__convert_string("could not read file")
        builder.call(
            self.runtime_functions['uni_error_set'],
            [builder.bitcast(error_message, char_pointer)],
        )
        builder.ret(ir.Constant(char_pointer, None))
        return function

    def __increment_counter(self) -> int:
        self.counter += 1
        return self.counter
    
    def compile(self, node: Node) -> None:
        if node is None:
            return

        match node.type():
            case NodeType.program:
                return self.__visit_program(node)

            #statements
            case NodeType.expression_statement:
                self.__visit_expression_statement(node)
            case NodeType.Letstatement:
                self.__visit_Let_statement(node)
            case NodeType.functionstatement:
                self.__visit_function_statment(node)
            case NodeType.blockstatement:
                self.__visit_block_statement(node) 
            case NodeType.returnstatement:
                self.__visit_return_expression(node)
            case NodeType.assingstatement:
                self.__visit_assign_statement(node)
            case NodeType.ifstatement:
                self.__visit_if_statement(node)
            case NodeType.WHILEstatement:
                self.__parse_while_statement(node)
            case NodeType.continuestatement:
                self.__visit_continue_statement(node)
            case NodeType.breakstatement:
                self.__visit_break_statement(node)
            case NodeType.forstatement:
                self.__visit_for_statements(node)
            case NodeType.forin_statement:
                self.__visit_forin_statement(node)
            case NodeType.trycatch_statement:
                self.__visit_trycatch_statement(node)
            case NodeType.importstatement:
                self.__visit_import_statement(node)
            case NodeType.externfunctionstatement:
                self.__visit_extern_function_statement(node)
            case NodeType.structdeclaration:
                pass
            case NodeType.arrayliteral:
                self.__visit_array_literal(node)
            case NodeType.arrayindexexpression:
                self.__visit_array_index_expression(node)
            case NodeType.structliteral:
                self.__visit_struct_literal(node)
            case NodeType.memberexpression:
                self.__resolve_value(node)

            case NodeType.in_fix_expression:
                self.__visit_infix_expression(node)
            case NodeType.callexpression:
                self.__visit_call_expression(node)
            case NodeType.postfixexpression:
                self.__visit_postfix_expression(node)

    def __visit_array_literal(self, node: arrayliteral) -> tuple[ir.Value, ir.Type]:
        elements = node.elements
        
        if not elements:
            element_type = self.type_map['int']
            array_type = ir.ArrayType(element_type, 0)
        else:
            _, element_type = self.__resolve_value(elements[0])
            array_type = ir.ArrayType(element_type, len(elements))
        
        array_ptr = self.builder.alloca(array_type)
        
        for i, elem in enumerate(elements):
            value, _ = self.__resolve_value(elem)
            ptr = self.builder.gep(array_ptr, [ir.Constant(ir.IntType(32), 0), 
            ir.Constant(ir.IntType(32), i)])
            self.builder.store(value, ptr)
        
        return array_ptr, array_type

    def __visit_array_index_expression(self, node: arrayindexexpression) -> tuple[ir.Value, ir.Type]:
        if node.array.type() == NodeType.IdentifierLiteral:
            binding = self.env.lookup(node.array.value)
            if binding is None:
                self.errors.append(f"compile error: identifier {node.array.value} has not been declared.")
                return None, None
            array_ptr, array_type = binding
            if isinstance(array_type, ir.PointerType):
                array_ptr = self.builder.load(array_ptr)
        else:
            array_ptr, array_type = self.__resolve_value(node.array)

        index_value, _ = self.__resolve_value(node.index)

        if isinstance(array_type, ir.PointerType):
            ptr = self.builder.gep(array_ptr, [index_value])
            value = self.builder.load(ptr)
            if isinstance(array_type.pointee, ir.IntType) and array_type.pointee.width < 32:
                value = self.builder.zext(value, ir.IntType(32))
                return value, ir.IntType(32)
            return value, array_type.pointee

        ptr = self.builder.gep(array_ptr, [ir.Constant(ir.IntType(32), 0), index_value])
        value = self.builder.load(ptr)

        if isinstance(array_type, ir.ArrayType):
            element_type = array_type.element
        else:
            element_type = self.type_map['int']

        return value, element_type

    def __visit_program(self, node: program) -> None:
        self.__register_struct_types(node)
        if self.errors:
            return
        for stmt in node.statements:
            self.compile(stmt)
    
    def __register_struct_types(self, node: program) -> None:
        declarations = [stmt for stmt in node.statements if isinstance(stmt, structdeclaration)]

        for declaration in declarations:
            if declaration.name in self.type_map:
                self.errors.append(f"compile error: type {declaration.name} is already declared.")
                continue
            llvm_type = self.module.context.get_identified_type(f"unistack.{declaration.name}")
            self.type_map[declaration.name] = llvm_type

        for declaration in declarations:
            llvm_type = self.type_map.get(declaration.name)
            if not isinstance(llvm_type, ir.IdentifiedStructType) or not llvm_type.is_opaque:
                continue

            fields: list[tuple[str, ir.Type]] = []
            seen_fields: set[str] = set()
            for field_name, field_type_name in declaration.fields:
                if field_name in seen_fields:
                    self.errors.append(
                        f"compile error: field {field_name} is declared more than once in {declaration.name}."
                    )
                    continue
                seen_fields.add(field_name)
                field_type = self.__lookup_type(field_type_name)
                if field_type is None:
                    self.errors.append(
                        f"compile error: unknown type {field_type_name} for field {declaration.name}.{field_name}."
                    )
                    continue
                fields.append((field_name, field_type))

            if len(fields) == len(declaration.fields):
                llvm_type.set_body(*(field_type for _, field_type in fields))
                self.struct_fields[declaration.name] = fields
        

    def __visit_expression_statement(self, node: expression_statement) -> Node:
        return self.compile(node.expr)
    #endregion

    def __visit_Let_statement(self, node: Letstatement) -> Node:
        name: str = node.name.value

        value, value_type = self.__resolve_value(node.value)

        if value is None or value_type is None:
            return

        if isinstance(value_type, ir.ArrayType):
            self.env.define(name, value, value_type)
            return

        declared_type = self.__lookup_type(node.value_type)
        if declared_type is None:
            self.errors.append(f"compile error: unknown variable type {node.value_type} for {name}.")
            return
        is_generic_pointer = (
            node.value_type in ('pointer', 'مؤشر')
            and isinstance(value_type, ir.PointerType)
            and isinstance(declared_type, ir.PointerType)
        )
        if value_type != declared_type and not is_generic_pointer:
            value = self.__coerce_value(value, value_type, declared_type)
            if value is None:
                self.errors.append(
                    f"compile error: cannot initialize {name} of type {declared_type} "
                    f"with a value of type {value_type}."
                )
                return
            value_type = declared_type

        # Normal variables
        ptr = self.builder.alloca(value_type, name=name)
        self.builder.store(value, ptr)
        self.env.define(name, ptr, value_type)

    def __visit_block_statement(self, node: blocktstatement) -> None:
        for stmt in node.statements:
            self.compile(stmt)

    def __visit_return_expression(self, node: returnstatement) -> None:
        value:expression = node.return_value
        value, type = self.__resolve_value(value)

        if value is None or type is None:
            return

        return_type = self.builder.block.parent.function_type.return_type
        if type != return_type:
            value = self.__coerce_value(value, type, return_type)
            if value is None:
                self.errors.append(
                    f"compile error: return value has type {type}, expected {return_type}."
                )
                return
        self.builder.ret(value)

    def __visit_function_statment(self, node: functionstatement) -> None:        
        name: str = node.name.value
        LLvm_name = "main" if name == "رئيسية" else name

        body: blocktstatement = node.body
        params: list[functionparameter] = node.parameters

        param_name: list[str] = [p.name for p in params]
        param_type: list[ir.Type] = []
        for parameter in params:
            parameter_type = self.__lookup_type(parameter.value_type)
            if parameter_type is None or isinstance(parameter_type, ir.VoidType):
                self.errors.append(
                    f"compile error: unknown or invalid parameter type "
                    f"{parameter.value_type} for {name}.{parameter.name}."
                )
                return
            param_type.append(parameter_type)
        return_type = self.__lookup_type(node.returt_type)
        if return_type is None:
            self.errors.append(f"compile error: unknown return type {node.returt_type} for {name}.")
            return

        FNty: ir.FunctionType = ir.FunctionType(return_type, param_type)
        
        existing = self.module.globals.get(LLvm_name)
        if existing is not None:
            if not isinstance(existing, ir.Function) or existing.function_type != FNty:
                self.errors.append(f"compile error: function signature mismatch for {name}.")
                return
            func = existing
        else:
            func = ir.Function(self.module, FNty, name=LLvm_name)

        if node.exported:
            self.exported_functions.add(LLvm_name)

        self.env.define(name, func, return_type)
        if node.is_prototype:
            return
        if func.blocks:
            self.errors.append(f"compile error: function {name} is defined more than once.")
            return

        block: ir.Block = func.append_basic_block(f'{LLvm_name}_entry')

        previous_builder = self.builder
        self.builder = ir.IRBuilder(block)

        params_ptr = []
        for i, typ in enumerate(param_type):
            ptr = self.builder.alloca(typ)
            self.builder.store(func.args[i], ptr)
            params_ptr.append(ptr)

        previous_env = self.env
        self.env = environment(parent=previous_env)
        for i, x in enumerate(zip(param_type, param_name)):
            typ = param_type[i]
            ptr = params_ptr[i]
            self.env.define(x[1], ptr, typ)

        self.compile(body)
        if not self.builder.block.is_terminated:
            if isinstance(return_type, ir.VoidType):
                self.builder.ret_void()
            else:
                self.errors.append(f"compile error: function {name} has no return value on every path.")
                self.builder.unreachable()

        self.env = previous_env
        self.env.define(name, func, return_type)

        self.builder = previous_builder

    def __visit_assign_statement(self, node: assingstatement) -> None:
        operator: str = node.operator
        right_value, right_type = self.__resolve_value(node.right_value)

        if right_value is None or right_type is None:
            return

        if isinstance(node.ident, memberexpression):
            target_ptr, target_type = self.__resolve_address(node.ident)
            if target_ptr is None:
                return
            if operator != '=':
                self.errors.append("compile error: compound assignment is not supported for struct fields.")
                return
            if right_value.type != target_type:
                self.errors.append(
                    f"compile error: cannot assign {right_value.type} to struct field of type {target_type}."
                )
                return
            self.builder.store(right_value, target_ptr)
            return

        if node.ident.type() == NodeType.arrayindexexpression:
            array_index_expr: arrayindexexpression = node.ident
            
            if array_index_expr.array.type() == NodeType.IdentifierLiteral:
                binding = self.env.lookup(array_index_expr.array.value)
                if binding is None:
                    self.errors.append(
                        f"compile error: identifier {array_index_expr.array.value} has not been declared."
                    )
                    return
                array_ptr, array_type = binding
                if isinstance(array_type, ir.PointerType):
                    array_ptr = self.builder.load(array_ptr)
            else:
                array_ptr, array_type = self.__resolve_value(array_index_expr.array)

            index_val, _ = self.__resolve_value(array_index_expr.index)

            if isinstance(array_type, ir.ArrayType):
                element_type = array_type.element
                target_ptr = self.builder.gep(
                    array_ptr, [ir.Constant(ir.IntType(32), 0), index_val]
                )
            else:
                element_type = array_type.pointee
                target_ptr = self.builder.gep(array_ptr, [index_val])
            if isinstance(element_type, ir.IntType) and isinstance(right_type, ir.IntType):
                if element_type.width > right_type.width:
                    right_value = self.builder.sext(right_value, element_type)
                elif element_type.width < right_type.width:
                    right_value = self.builder.trunc(right_value, element_type)
            elif right_type != element_type:
                self.errors.append(
                    f"compile error: cannot store {right_type} in a container of {element_type}."
                )
                return
            self.builder.store(right_value, target_ptr)
            return

        name: str = node.ident.value
        if self.env.lookup(name) is None:
            self.errors.append(f"compile error: identifier {name} has not been declared before it was re-assigned.")
            return

        var_ptr, _ = self.env.lookup(name)
        orig_value = self.builder.load(var_ptr)

        if operator == '=':
            converted_value = self.__coerce_value(right_value, right_type, orig_value.type)
            if converted_value is None:
                self.errors.append(
                    f"compile error: cannot assign {right_type} to {orig_value.type}."
                )
                return
            self.builder.store(converted_value, var_ptr)
            return

        if right_type != orig_value.type:
            right_value = self.__coerce_value(right_value, right_type, orig_value.type)
            if right_value is None:
                self.errors.append(
                    f"compile error: cannot use {right_type} with {orig_value.type} "
                    f"in compound assignment."
                )
                return
            right_type = orig_value.type

        value = None

        match operator:
            case '+=':
                if isinstance(orig_value.type, ir.IntType):
                    value = self.builder.add(orig_value, right_value)
                else:
                    value = self.builder.fadd(orig_value, right_value)
            case '-=':
                if isinstance(orig_value.type, ir.IntType):
                    value = self.builder.sub(orig_value, right_value)
                else:
                    value = self.builder.fsub(orig_value, right_value)
            case '*=':
                if isinstance(orig_value.type, ir.IntType):
                    value = self.builder.mul(orig_value, right_value)
                else:
                    value = self.builder.fmul(orig_value, right_value)
            case '/=':
                if isinstance(orig_value.type, ir.IntType):
                    value = self.builder.sdiv(orig_value, right_value)
                else:
                    value = self.builder.fdiv(orig_value, right_value)
            case _:
                self.errors.append(f"compile error: unsupported assignment operator {operator}.")
                return

        self.builder.store(value, var_ptr)

    def __visit_if_statement(self, node: ifstatement) -> None:
        condition = node.condition
        consesquence = node.consesquence
        alternative = node.alternative

        test, _ = self.__resolve_value(condition)

        if alternative  is None:
            with self.builder.if_then(test):
                self.compile(consesquence)
        else:
            with self.builder.if_else(test) as (true, otherwise):
                with true:
                    self.compile(consesquence)
                with otherwise:
                    self.compile(alternative)

    def __parse_while_statement(self, node: WHILEstatement) -> None:
        condition: expression = node.condition
        body: blocktstatement = node.body

        condition_block = self.builder.append_basic_block(
            f"While_loop_condition_{self.__increment_counter()}"
        )
        body_block = self.builder.append_basic_block(f"While_loop_entry_{self.counter}")
        exit_block = self.builder.append_basic_block(f"While_loop_otherwise_{self.counter}")
        self.builder.branch(condition_block)
        self.builder.position_at_start(condition_block)
        test, _ = self.__resolve_value(condition)
        self.builder.cbranch(test, body_block, exit_block)
        self.breakpoints.append(exit_block)
        self.continues.append(condition_block)
        self.builder.position_at_start(body_block)
        self.compile(body)
        if not self.builder.block.is_terminated:
            self.builder.branch(condition_block)
        self.builder.position_at_start(exit_block)
        self.breakpoints.pop()
        self.continues.pop()

    def __visit_break_statement(self, node: breakstatement) -> None:
        if not self.breakpoints:
            self.errors.append("compile error: break used outside a loop.")
            return
        if not self.builder.block.is_terminated:
            self.builder.branch(self.breakpoints[-1])

    def __visit_continue_statement(self, node: continuestatement) -> None:
        if not self.continues:
            self.errors.append("compile error: continue used outside a loop.")
            return
        if not self.builder.block.is_terminated:
            self.builder.branch(self.continues[-1])

    def __visit_for_statements(self, node: forstatements) -> None:
        var_declaration: Letstatement = node.var_declaration
        condition: expression = node.condition
        action: assingstatement = node.action
        body: blocktstatement = node.body

        previous_env = self.env
        self.env = environment(parent=previous_env)
        self.compile(var_declaration)

        condition_block = self.builder.append_basic_block(
            f"for_condition_{self.__increment_counter()}"
        )
        for_loop_entry = self.builder.append_basic_block(f"for_loop_entry_{self.__increment_counter()}")
        action_block = self.builder.append_basic_block(f"for_action_{self.__increment_counter()}")
        for_loop_otherwise = self.builder.append_basic_block(f"for_loop_otherwise_{self.counter}")

        self.breakpoints.append(for_loop_otherwise)
        self.continues.append(action_block)

        self.builder.branch(condition_block)
        self.builder.position_at_start(condition_block)
        test, _ = self.__resolve_value(condition)
        self.builder.cbranch(test, for_loop_entry, for_loop_otherwise)
        self.builder.position_at_start(for_loop_entry)

        self.compile(body)
        if not self.builder.block.is_terminated:
            self.builder.branch(action_block)

        self.builder.position_at_start(action_block)
        self.compile(action)
        if not self.builder.block.is_terminated:
            self.builder.branch(condition_block)

        self.builder.position_at_start(for_loop_otherwise)

        self.breakpoints.pop()
        self.continues.pop()
        self.env = previous_env

    def __visit_forin_statement(self, node: forin_statement) -> None:
        iterable, iterable_type = self.__resolve_value(node.iterable)
        if iterable_type not in (self.list_pointer_type, self.map_pointer_type):
            self.errors.append("compile error: for-in expects a dynamic list or map.")
            return

        self.needs_runtime = True
        handle = self.builder.bitcast(iterable, self.type_map['pointer'])
        index_ptr = self.builder.alloca(ir.IntType(64))
        self.builder.store(ir.Constant(ir.IntType(64), 0), index_ptr)
        condition_block = self.builder.append_basic_block(
            f"for_in_condition_{self.__increment_counter()}"
        )
        body_block = self.builder.append_basic_block(
            f"for_in_body_{self.counter}"
        )
        increment_block = self.builder.append_basic_block(
            f"for_in_increment_{self.counter}"
        )
        exit_block = self.builder.append_basic_block(
            f"for_in_exit_{self.counter}"
        )

        self.builder.branch(condition_block)
        self.builder.position_at_start(condition_block)
        if iterable_type == self.list_pointer_type:
            length = self.builder.call(
                self.runtime_functions['uni_list_length'], [handle]
            )
        else:
            length = self.builder.call(
                self.runtime_functions['uni_map_length'], [handle]
            )
        index = self.builder.load(index_ptr)
        keep_going = self.builder.icmp_signed('<', index, length)
        self.builder.cbranch(keep_going, body_block, exit_block)

        self.breakpoints.append(exit_block)
        self.continues.append(increment_block)
        self.builder.position_at_start(body_block)
        item_value: ir.Value
        item_type: ir.Type
        if iterable_type == self.list_pointer_type:
            output = self.builder.alloca(self.value_type)
            self.builder.store(ir.Constant(self.value_type, None), output)
            self.builder.call(
                self.runtime_functions['uni_list_get'],
                [handle, index, output],
            )
            item_value = self.builder.load(output)
            item_type = self.value_type
        else:
            item_value = self.builder.call(
                self.runtime_functions['uni_map_key_at'], [handle, index]
            )
            item_type = self.type_map['str']

        previous_env = self.env
        self.env = environment(parent=previous_env)
        item_slot = self.builder.alloca(item_type, name=node.variable_name)
        self.builder.store(item_value, item_slot)
        self.env.define(node.variable_name, item_slot, item_type)
        self.compile(node.body)
        if not self.builder.block.is_terminated:
            self.builder.branch(increment_block)

        self.builder.position_at_start(increment_block)
        next_index = self.builder.add(
            self.builder.load(index_ptr), ir.Constant(ir.IntType(64), 1)
        )
        self.builder.store(next_index, index_ptr)
        self.builder.branch(condition_block)
        self.builder.position_at_start(exit_block)
        self.env = previous_env
        self.breakpoints.pop()
        self.continues.pop()

    def __visit_trycatch_statement(self, node: trycatch_statement) -> None:
        self.needs_runtime = True
        self.builder.call(self.runtime_functions['uni_error_clear'], [])
        self.__resolve_value(node.expression_value)
        has_error = self.builder.call(self.runtime_functions['uni_error_has'], [])
        catch_block = self.builder.append_basic_block(
            f"catch_{self.__increment_counter()}"
        )
        merge_block = self.builder.append_basic_block(f"try_merge_{self.counter}")
        self.builder.cbranch(
            self.builder.icmp_signed('!=', has_error, ir.Constant(ir.IntType(32), 0)),
            catch_block,
            merge_block,
        )

        self.builder.position_at_start(catch_block)
        error_text = self.builder.call(self.runtime_functions['uni_error_take'], [])
        previous_env = self.env
        self.env = environment(parent=previous_env)
        error_slot = self.builder.alloca(self.type_map['str'], name=node.error_name)
        self.builder.store(error_text, error_slot)
        self.env.define(node.error_name, error_slot, self.type_map['str'])
        self.compile(node.catch_body)
        self.env = previous_env
        if not self.builder.block.is_terminated:
            self.builder.branch(merge_block)

        self.builder.position_at_start(merge_block)

    @staticmethod

    def resolve_library_root() -> Path:
        candidates = [
            Path(sys.executable).resolve().parent / "library",
            Path.cwd() / "library",
            Path(__file__).resolve().parent / "library",
        ]
        for candidate in candidates:
            if candidate.is_dir():
                return candidate
        return candidates[0]

    def __visit_import_statement(self, node: importstatement) -> None:

        library_name = node.file_path

        requested_path = Path(library_name)
        if not requested_path.is_absolute():
            requested_path = self.native_library_directory / requested_path

        if requested_path.is_file():
            entry_file = requested_path
            module_name = requested_path.stem
        else:
            library_dir = self.library_path / library_name
            if not library_dir.is_dir() and not library_name.endswith(".us"):
                library_dir = self.library_path / f"{library_name}.us"

            if not library_dir.is_dir():
                self.errors.append(f"ImportError: library '{library_name}' not found.")
                return

            entry_file = library_dir / "init.unistack"
            if not entry_file.is_file():
                entry_file = library_dir / "init.us"
            module_name = library_dir.name.removesuffix(".us")

        if not entry_file.is_file():
            self.errors.append(
                f"ImportError: '{library_name}' has no init.unistack or init.us file."
            )
            return

        entry_path = str(entry_file.resolve())

        if entry_path in self.global_parsed_pallets:
            exports = self.__get_module_exports(self.global_parsed_pallets[entry_path])
            self.imported_modules[library_name] = exports
            self.imported_modules[module_name] = exports
            return

        try:
            with open(entry_path, "r", encoding="utf-8") as f:
                library_code = f.read()

            lexer = Lexer(source=library_code)
            p = parser(lexar=lexer)

            library_program = p.parse_program()

            if p.errors:
                self.errors.extend(
                    [f"Library {library_name}: {err}" for err in p.errors]
                )
                return

            self.global_parsed_pallets[entry_path] = library_program

            previous_directory = self.native_library_directory
            self.native_library_directory = entry_file.parent
            try:
                self.compile(node=library_program)
            finally:
                self.native_library_directory = previous_directory
            exports = self.__get_module_exports(library_program)
            self.imported_modules[library_name] = exports
            self.imported_modules[module_name] = exports

        except Exception as e:
            traceback.print_exc()
            self.errors.append(
                f"ImportError: failed to load '{library_name}': {e}"
            )

    def __get_module_exports(self, node: program) -> set[str]:
        exports = set()
        for stmt in node.statements:
            if isinstance(stmt, functionstatement):
                exports.add(stmt.name.value)
            elif isinstance(stmt, externfunctionstatement):
                exports.add(stmt.name)
        return exports

    def __visit_extern_function_statement(self, node: externfunctionstatement) -> None:
        if node.name in self.module.globals:
            self.errors.append(
                f"compile error: native function {node.name} conflicts with an existing function."
            )
            return

        parameter_types = []
        for parameter in node.parameters:
            parameter_type = self.__lookup_type(parameter.value_type)
            if parameter_type is None:
                self.errors.append(
                    f"compile error: unknown parameter type {parameter.value_type} "
                    f"for native function {node.name}."
                )
                return
            parameter_types.append(parameter_type)

        return_type = self.__lookup_type(node.return_type)
        if return_type is None:
            self.errors.append(
                f"compile error: unknown return type {node.return_type} "
                f"for native function {node.name}."
            )
            return

        function_type = ir.FunctionType(return_type, parameter_types)
        function = ir.Function(self.module, function_type, name=node.name)
        self.env.define(node.name, function, return_type)
        library_path = Path(node.library_path)
        if not library_path.is_absolute():
            library_path = self.native_library_directory / library_path
        self.native_libraries.add(str(library_path.resolve()))
        self.native_function_names.add(node.name)

    def __visit_struct_literal(self, node: structliteral) -> tuple[ir.Value, ir.Type]:
        struct_type = self.type_map.get(node.name)
        fields = self.struct_fields.get(node.name)
        if not isinstance(struct_type, ir.IdentifiedStructType) or fields is None:
            self.errors.append(f"compile error: struct type {node.name} has not been declared.")
            return None, None

        values_by_name = dict(node.fields)
        field_indexes = {field_name: index for index, (field_name, _) in enumerate(fields)}
        for field_name in values_by_name:
            if field_name not in field_indexes:
                self.errors.append(f"compile error: {node.name} has no field named {field_name}.")
                return None, None

        value = ir.Constant(struct_type, None)
        for field_name, field_value in node.fields:
            field_index = field_indexes[field_name]
            compiled_value, actual_type = self.__resolve_value(field_value)
            expected_type = fields[field_index][1]
            if actual_type != expected_type:
                self.errors.append(
                    f"compile error: field {node.name}.{field_name} expects {expected_type}, got {actual_type}."
                )
                return None, None
            value = self.builder.insert_value(value, compiled_value, field_index)
        return value, struct_type

    def __resolve_address(self, node: expression) -> tuple[ir.Value, ir.Type]:
        if isinstance(node, Identifierliteral):
            binding = self.env.lookup(node.value)
            if binding is None:
                self.errors.append(f"compile error: identifier {node.value} has not been declared.")
                return None, None
            return binding

        if isinstance(node, structliteral):
            value, value_type = self.__resolve_value(node)
            pointer = self.builder.alloca(value_type)
            self.builder.store(value, pointer)
            return pointer, value_type

        if isinstance(node, memberexpression):
            base_ptr, base_type = self.__resolve_address(node.left_node)
            if base_ptr is None or not isinstance(base_type, ir.IdentifiedStructType):
                self.errors.append(f"compile error: {node.member} is not a field of a struct value.")
                return None, None

            fields = self.struct_fields.get(base_type.name.removeprefix("unistack."))
            if fields is None:
                self.errors.append(f"compile error: missing field metadata for {base_type.name}.")
                return None, None
            for index, (field_name, field_type) in enumerate(fields):
                if field_name == node.member:
                    pointer = self.builder.gep(
                        base_ptr,
                        [ir.Constant(ir.IntType(32), 0), ir.Constant(ir.IntType(32), index)],
                    )
                    return pointer, field_type
            self.errors.append(f"compile error: struct {base_type.name} has no field named {node.member}.")
            return None, None

        self.errors.append("compile error: expression is not an assignable struct field.")
        return None, None

    def __visit_infix_expression(self, node: infix_expression) -> None:
        operator: str = node.operator
        left_value, left_type = self.__resolve_value(node.left_node)
        right_value, right_type = self.__resolve_value(node.right_node)

        if left_value is None or left_type is None:
            return None, None
        if right_value is None or right_type is None:
            return None, None

        if (
            operator in ('==', '!=')
            and isinstance(left_type, ir.PointerType)
            and isinstance(right_type, ir.PointerType)
            and (isinstance(node.left_node, nullLiteral) or isinstance(node.right_node, nullLiteral))
        ):
            raw_pointer_type = self.type_map['pointer']
            left_value = self.builder.bitcast(left_value, raw_pointer_type)
            right_value = self.builder.bitcast(right_value, raw_pointer_type)
            return self.builder.icmp_unsigned(operator, left_value, right_value), ir.IntType(1)

        if left_type == self.value_type or right_type == self.value_type:
            left_boxed = self.__box_value(left_value, left_type, node.left_node)
            right_boxed = self.__box_value(right_value, right_type, node.right_node)
            if left_boxed is None or right_boxed is None:
                return None, None
            left_pointer = self.builder.alloca(self.value_type)
            right_pointer = self.builder.alloca(self.value_type)
            output_pointer = self.builder.alloca(self.value_type)
            self.builder.store(left_boxed, left_pointer)
            self.builder.store(right_boxed, right_pointer)
            operations = {
                '+': 0, '-': 1, '*': 2, '/': 3, '%': 4,
                '==': 5, '!=': 6, '<': 7, '<=': 8, '>': 9, '>=': 10,
            }
            operation = operations.get(operator)
            if operation is None:
                self.errors.append(f"compile error: unsupported dynamic operator {operator}.")
                return None, None
            self.needs_runtime = True
            self.builder.call(
                self.runtime_functions['uni_value_binary'],
                [
                    ir.Constant(ir.IntType(32), operation),
                    left_pointer,
                    right_pointer,
                    output_pointer,
                ],
            )
            result = self.builder.load(output_pointer)
            if operator in ('==', '!=', '<', '<=', '>', '>='):
                return self.builder.icmp_unsigned(
                    '!=',
                    self.builder.extract_value(result, 2),
                    ir.Constant(ir.IntType(64), 0),
                ), ir.IntType(1)
            return result, self.value_type

        value = None
        Type = None
        if (
            isinstance(left_type, ir.PointerType)
            and isinstance(right_type, ir.PointerType)
            and left_type.pointee == ir.IntType(8)
            and right_type.pointee == ir.IntType(8)
        ):
            if isinstance(node.left_node, nullLiteral) or isinstance(node.right_node, nullLiteral):
                if operator in ('==', '!='):
                    return self.builder.icmp_unsigned(operator, left_value, right_value), ir.IntType(1)
                self.errors.append("compile error: null values support only equality comparisons.")
                return None, None
            if operator == '+':
                value = self.builder.call(self.string_concat_function, [left_value, right_value])
                return value, self.type_map['str']
            if operator in ('==', '!=', '<', '<=', '>', '>='):
                comparison = self.builder.call(self.strcmp_function, [left_value, right_value])
                value = self.builder.icmp_signed(operator, comparison, ir.Constant(ir.IntType(32), 0))
                return value, ir.IntType(1)
        elif isinstance(left_type, ir.IntType) and isinstance(right_type, ir.IntType):
            Type = ir.IntType(1) if operator in ('<', '<=', '>', '>=', '==', '!=') else left_type
            match operator:
                case '+':
                    value = self.builder.add(left_value, right_value)
                case '-':
                    value = self.builder.sub(left_value, right_value)
                case '*':
                    value = self.builder.mul(left_value, right_value)
                case '/':
                    value = self.builder.sdiv(left_value, right_value)
                case '%':
                    value = self.builder.srem(left_value, right_value)
                case '^':
                    pass
                case '<':
                    value = self.builder.icmp_signed('<', left_value, right_value)
                case '<=':
                    value = self.builder.icmp_signed('<=', left_value, right_value)
                case '>':
                    value = self.builder.icmp_signed('>', left_value, right_value)
                case '>=':
                    value = self.builder.icmp_signed('>=', left_value, right_value)
                case '==':
                    value = self.builder.icmp_signed('==', left_value, right_value)
                case '!=':
                    value = self.builder.icmp_signed('!=', left_value, right_value)
                case '&&':
                    value = self.builder.and_(left_value, right_value)
                    Type = ir.IntType(1)
                case '||':
                    value = self.builder.or_(left_value, right_value)
                    Type = ir.IntType(1)

        elif isinstance(left_type, ir.FloatType) and isinstance(right_type, ir.FloatType):
            Type = ir.IntType(1) if operator in ('<', '<=', '>', '>=', '==', '!=') else left_type
            match operator:
                case '+':
                    value = self.builder.fadd(left_value, right_value)
                case '-':
                    value = self.builder.fsub(left_value, right_value)
                case '*':
                    value = self.builder.fmul(left_value, right_value)
                case '/':
                    value = self.builder.fdiv(left_value, right_value)
                case '%':
                    value = self.builder.frem(left_value, right_value)
                case '^':
                    # todo:
                    pass
                case '<':
                    value = self.builder.fcmp_ordered('<', left_value, right_value)
                case '<=':
                    value = self.builder.fcmp_ordered('<=', left_value, right_value)
                case '>':
                    value = self.builder.fcmp_ordered('>', left_value, right_value)
                case '>=':
                    value = self.builder.fcmp_ordered('>=', left_value, right_value)
                case '==':
                    value = self.builder.fcmp_ordered('==', left_value, right_value)
                case '!=':
                    value = self.builder.fcmp_ordered('!=', left_value, right_value)
        elif isinstance(left_type, ir.DoubleType) and isinstance(right_type, ir.DoubleType):
            Type = ir.IntType(1) if operator in ('<', '<=', '>', '>=', '==', '!=') else left_type
            match operator:
                case '+':
                    value = self.builder.fadd(left_value, right_value)
                case '-':
                    value = self.builder.fsub(left_value, right_value)
                case '*':
                    value = self.builder.fmul(left_value, right_value)
                case '/':
                    value = self.builder.fdiv(left_value, right_value)
                case '%':
                    value = self.builder.frem(left_value, right_value)
                case '<':
                    value = self.builder.fcmp_ordered('<', left_value, right_value)
                case '<=':
                    value = self.builder.fcmp_ordered('<=', left_value, right_value)
                case '>':
                    value = self.builder.fcmp_ordered('>', left_value, right_value)
                case '>=':
                    value = self.builder.fcmp_ordered('>=', left_value, right_value)
                case '==':
                    value = self.builder.fcmp_ordered('==', left_value, right_value)
                case '!=':
                    value = self.builder.fcmp_ordered('!=', left_value, right_value)
        return value, Type

    def __visit_call_expression(self, node: callexpression) -> tuple[ir.Instruction, ir.Type]:
        if isinstance(node.function, Identifierliteral):
            name = node.function.value
        elif (
            isinstance(node.function, memberexpression)
            and isinstance(node.function.left_node, Identifierliteral)
        ):
            module_name = node.function.left_node.value
            name = node.function.member
            exports = self.imported_modules.get(module_name)
            if exports is None:
                self.errors.append(
                    f"compile error: module {module_name} has not been imported."
                )
                return None, None
            if name not in exports:
                self.errors.append(
                    f"compile error: module {module_name} has no function named {name}."
                )
                return None, None
        else:
            self.errors.append(
                "compile error: function calls must use a function name or module.function."
            )
            return None, None

        if isinstance(node.function, Identifierliteral):
            name = BUILTIN_ALIASES.get(name, name)
        params: list[expression] = node.argument

        if name == 'alloc':
            if len(params) != 1 or not isinstance(params[0], Identifierliteral):
                self.errors.append("compile error: alloc expects one type name, such as alloc(i32).")
                return None, None
            type_name = TYPE_ALIASES.get(params[0].value, params[0].value)
            allocated_type = self.__lookup_type(type_name)
            if allocated_type is None or isinstance(allocated_type, ir.VoidType):
                self.errors.append(f"compile error: alloc cannot allocate type {type_name}.")
                return None, None
            try:
                size = self.__sizeof_type(allocated_type)
            except ValueError as error:
                self.errors.append(f"compile error: {error}")
                return None, None
            malloc_func, _ = self.env.lookup('malloc')
            raw_pointer = self.builder.call(malloc_func, [ir.Constant(ir.IntType(64), size)])
            return self.builder.bitcast(raw_pointer, ir.PointerType(allocated_type)), ir.PointerType(allocated_type)

        if name in ('ref', 'address'):
            if len(params) != 1:
                self.errors.append(f"compile error: {name} expects one assignable value.")
                return None, None
            pointer, value_type = self.__resolve_address(params[0])
            if pointer is None:
                return None, None
            return pointer, ir.PointerType(value_type)

        if name == 'deref':
            if len(params) != 1:
                self.errors.append("compile error: deref expects one pointer.")
                return None, None
            pointer, pointer_type = self.__resolve_value(params[0])
            if not isinstance(pointer_type, ir.PointerType):
                self.errors.append("compile error: deref expects a pointer value.")
                return None, None
            value = self.builder.load(pointer)
            return value, pointer_type.pointee

        if name == 'is_null':
            if len(params) != 1:
                self.errors.append("compile error: is_null expects one pointer value.")
                return None, None
            pointer, pointer_type = self.__resolve_value(params[0])
            if pointer_type == self.value_type:
                tag = self.builder.extract_value(pointer, 0)
                return self.builder.icmp_unsigned(
                    '==', tag, ir.Constant(ir.IntType(32), 0)
                ), ir.IntType(1)
            if not isinstance(pointer_type, ir.PointerType):
                self.errors.append("compile error: is_null expects a pointer value.")
                return None, None
            return self.builder.icmp_unsigned(
                '==', pointer, ir.Constant(pointer_type, None)
            ), ir.IntType(1)

        if name == 'free':
            if len(params) != 1:
                self.errors.append("compile error: free expects one pointer.")
                return None, None
            pointer, pointer_type = self.__resolve_value(params[0])
            if not isinstance(pointer_type, ir.PointerType):
                self.errors.append("compile error: free expects a pointer value.")
                return None, None
            raw_pointer_type = self.type_map['pointer']
            if self.needs_runtime or pointer_type in (
                self.list_pointer_type,
                self.map_pointer_type,
                self.object_pointer_type,
            ):
                self.needs_runtime = True
                pointer = self.builder.bitcast(pointer, raw_pointer_type)
                free_func = self.runtime_functions['uni_free']
            else:
                if pointer_type != raw_pointer_type:
                    pointer = self.builder.bitcast(pointer, raw_pointer_type)
                free_func, _ = self.env.lookup('free')
            return self.builder.call(free_func, [pointer]), ir.VoidType()

        if name in ('concat', 'slice', 'find', 'char_at', 'byte_at', 'len', 'utf8_length', 'read_file', 'to_string', 'type_of',
                    'min', 'max', 'abs', 'round', 'floor', 'ceil',
                    'list_new', 'push', 'pop', 'get', 'set', 'list_length',
                    'map_new', 'map_set', 'map_get', 'map_has',
                    'object_new', 'object_set', 'object_get',
                    'object_set_parent', 'object_add_child',
                    'json_encode', 'json_decode', 'result_ok', 'result_err',
                    'is_ok', 'unwrap'):
            return self.__visit_runtime_builtin(name, params)

        args = []
        types = []

        if len(params) > 0:
            for x in params:
                p_val, p_type = self.__resolve_value(x)
                if p_val is None or p_type is None:
                    self.errors.append(
                        f"compile error: could not resolve an argument in call to `{name}`."
                    )
                    return None, None
                args.append(p_val)
                types.append(p_type)

        match name:
            case 'printf' | 'print':
                ret = self.builtin_printf(params=args, return_type=types[0])
                ret_type = self.type_map['int']
            case _:
                binding = self.env.lookup(name)
                if binding is None:
                    self.errors.append(f"compile error: function {name} has not been declared.")
                    return None, None
                func, ret_type = binding
                if isinstance(func, ir.Function):
                    if not func.function_type.var_arg and len(args) != len(func.function_type.args):
                        self.errors.append(
                            f"compile error: function {name} expects "
                            f"{len(func.function_type.args)} arguments, got {len(args)}."
                        )
                        return None, None

                    for index, expected_type in enumerate(func.function_type.args):
                        if index >= len(args):
                            break
                        actual_type = args[index].type
                        converted = self.__coerce_value(args[index], actual_type, expected_type)
                        if converted is None:
                            self.errors.append(
                                f"compile error: argument {index + 1} of function {name} "
                                f"has type {actual_type}, expected {expected_type}."
                            )
                            return None, None
                        args[index] = converted
                    ret = self.builder.call(func, args)
                elif (
                    isinstance(ret_type, ir.PointerType)
                    and isinstance(ret_type.pointee, ir.FunctionType)
                ):
                    function_type = ret_type.pointee
                    if len(args) != len(function_type.args):
                        self.errors.append(
                            f"compile error: callback {name} expects "
                            f"{len(function_type.args)} arguments, got {len(args)}."
                        )
                        return None, None
                    for index, expected_type in enumerate(function_type.args):
                        converted = self.__coerce_value(
                            args[index], args[index].type, expected_type
                        )
                        if converted is None:
                            self.errors.append(
                                f"compile error: callback argument {index + 1} has type "
                                f"{args[index].type}, expected {expected_type}."
                            )
                            return None, None
                        args[index] = converted
                    ret = self.builder.call(self.builder.load(func), args)
                    ret_type = function_type.return_type
                else:
                    self.errors.append(f"compile error: {name} is not callable.")
                    return None, None

        return ret, ret_type

    def __visit_runtime_builtin(
        self,
        name: str,
        params: list[expression],
    ) -> tuple[ir.Value, ir.Type]:
        if name == 'list_new':
            if params:
                self.errors.append("compile error: list_new takes no arguments.")
                return None, None
            self.needs_runtime = True
            raw_list = self.builder.call(self.runtime_functions['uni_list_new'], [])
            return self.builder.bitcast(raw_list, self.list_pointer_type), self.list_pointer_type

        if name in ('push', 'pop', 'get', 'set', 'list_length'):
            return self.__visit_list_builtin(name, params)

        if name == 'map_new':
            if params:
                self.errors.append("compile error: map_new takes no arguments.")
                return None, None
            self.needs_runtime = True
            raw_map = self.builder.call(self.runtime_functions['uni_map_new'], [])
            return self.builder.bitcast(raw_map, self.map_pointer_type), self.map_pointer_type

        if name == 'object_new':
            if params:
                self.errors.append("compile error: object_new takes no arguments.")
                return None, None
            self.needs_runtime = True
            raw_object = self.builder.call(self.runtime_functions['uni_object_new'], [])
            return self.builder.bitcast(raw_object, self.object_pointer_type), self.object_pointer_type

        if name in ('map_set', 'map_get', 'map_has'):
            return self.__visit_map_builtin(name, params)

        if name in ('object_set', 'object_get', 'object_set_parent', 'object_add_child'):
            return self.__visit_object_builtin(name, params)

        if name == 'json_encode':
            if len(params) != 1:
                self.errors.append("compile error: json_encode expects one value.")
                return None, None
            value, value_type = self.__resolve_value(params[0])
            boxed = self.__box_value(value, value_type, params[0])
            if boxed is None:
                return None, None
            self.needs_runtime = True
            value_pointer = self.builder.alloca(self.value_type)
            self.builder.store(boxed, value_pointer)
            return self.builder.call(
                self.runtime_functions['uni_json_encode'], [value_pointer]
            ), self.type_map['str']

        if name == 'json_decode':
            if len(params) != 1:
                self.errors.append("compile error: json_decode expects one string.")
                return None, None
            text, text_type = self.__resolve_value(params[0])
            if text_type != self.type_map['str']:
                self.errors.append("compile error: json_decode expects a string.")
                return None, None
            self.needs_runtime = True
            output = self.builder.alloca(self.value_type)
            self.builder.store(ir.Constant(self.value_type, None), output)
            self.builder.call(self.runtime_functions['uni_json_decode'], [text, output])
            return self.builder.load(output), self.value_type

        if name in ('result_ok', 'result_err'):
            if len(params) != 1:
                self.errors.append(f"compile error: {name} expects one value.")
                return None, None
            value, value_type = self.__resolve_value(params[0])
            boxed = self.__box_value(value, value_type, params[0])
            if boxed is None:
                return None, None
            self.needs_runtime = True
            value_pointer = self.builder.alloca(self.value_type)
            self.builder.store(boxed, value_pointer)
            pointer = self.builder.call(
                self.runtime_functions['uni_result_new'],
                [ir.Constant(ir.IntType(32), 1 if name == 'result_ok' else 0), value_pointer],
            )
            result = ir.Constant(self.value_type, None)
            result = self.builder.insert_value(result, ir.Constant(ir.IntType(32), 10), 0)
            result = self.builder.insert_value(result, ir.Constant(ir.IntType(32), 0), 1)
            result = self.builder.insert_value(result, ir.Constant(ir.IntType(64), 0), 2)
            result = self.builder.insert_value(result, ir.Constant(ir.DoubleType(), 0.0), 3)
            result = self.builder.insert_value(result, pointer, 4)
            return result, self.value_type

        if name in ('is_ok', 'unwrap'):
            if len(params) != 1:
                self.errors.append(f"compile error: {name} expects one Result value.")
                return None, None
            value, value_type = self.__resolve_value(params[0])
            if value_type != self.value_type:
                self.errors.append(f"compile error: {name} expects a Result or dynamic value.")
                return None, None
            self.needs_runtime = True
            value_pointer = self.builder.alloca(self.value_type)
            self.builder.store(value, value_pointer)
            if name == 'is_ok':
                status = self.builder.call(
                    self.runtime_functions['uni_result_is_ok'], [value_pointer]
                )
                return self.builder.icmp_signed('!=', status, ir.Constant(ir.IntType(32), 0)), ir.IntType(1)
            output = self.builder.alloca(self.value_type)
            self.builder.store(ir.Constant(self.value_type, None), output)
            self.builder.call(
                self.runtime_functions['uni_result_unwrap'],
                [value_pointer, output],
            )
            return self.builder.load(output), self.value_type

        if name == 'concat':
            if len(params) != 2:
                self.errors.append("compile error: concat expects two strings.")
                return None, None
            values = [self.__resolve_value(param) for param in params]
            if any(value_type != self.type_map['str'] for _, value_type in values):
                self.errors.append("compile error: concat expects two strings.")
                return None, None
            return self.builder.call(self.string_concat_function, [value for value, _ in values]), self.type_map['str']

        if name == 'find':
            if len(params) != 2:
                self.errors.append("compile error: find expects a string and a search pattern.")
                return None, None
            text, text_type = self.__resolve_value(params[0])
            pattern, pattern_type = self.__resolve_value(params[1])
            if text_type != self.type_map['str'] or pattern_type != self.type_map['str']:
                self.errors.append("compile error: find expects two strings.")
                return None, None
            match_pointer = self.builder.call(self.strstr_function, [text, pattern])
            is_missing = self.builder.icmp_unsigned(
                '==', match_pointer, ir.Constant(self.type_map['str'], None)
            )
            text_address = self.builder.ptrtoint(text, ir.IntType(64))
            match_address = self.builder.ptrtoint(match_pointer, ir.IntType(64))
            offset = self.builder.trunc(
                self.builder.sub(match_address, text_address),
                ir.IntType(32),
            )
            return self.builder.select(
                is_missing, ir.Constant(ir.IntType(32), -1), offset
            ), ir.IntType(32)

        if name == 'slice':
            if len(params) != 3:
                self.errors.append("compile error: slice expects a string, start, and length.")
                return None, None
            text, text_type = self.__resolve_value(params[0])
            start, start_type = self.__resolve_value(params[1])
            length, length_type = self.__resolve_value(params[2])
            if text_type != self.type_map['str']:
                self.errors.append("compile error: slice expects a string as its first argument.")
                return None, None
            if not isinstance(start_type, ir.IntType) or not isinstance(length_type, ir.IntType):
                self.errors.append("compile error: slice start and length must be integers.")
                return None, None
            start = self.__integer_cast(start, start_type, ir.IntType(64))
            length = self.__integer_cast(length, length_type, ir.IntType(64))
            self.needs_runtime = True
            result = self.builder.call(
                self.runtime_functions['uni_utf8_slice'], [text, start, length]
            )
            return result, self.type_map['str']

        if name in ('char_at', 'byte_at'):
            if len(params) != 2:
                self.errors.append(f"compile error: {name} expects a string and an index.")
                return None, None
            text, text_type = self.__resolve_value(params[0])
            index, index_type = self.__resolve_value(params[1])
            if text_type != self.type_map['str'] or not isinstance(index_type, ir.IntType):
                self.errors.append(f"compile error: {name} expects a string and an integer index.")
                return None, None
            if name == 'char_at':
                codepoint_index = self.__integer_cast(index, index_type, ir.IntType(32))
                return self.builder.call(
                    self.utf8_char_at_function, [text, codepoint_index]
                ), ir.IntType(32)
            index = self.__integer_cast(index, index_type, ir.IntType(64))
            character_pointer = self.builder.gep(text, [index])
            character = self.builder.zext(
                self.builder.load(character_pointer), ir.IntType(32)
            )
            return character, ir.IntType(32)

        if name in ('len', 'utf8_length'):
            if len(params) != 1:
                self.errors.append("compile error: utf8_length expects one string.")
                return None, None
            text, text_type = self.__resolve_value(params[0])
            if text_type == self.list_pointer_type and name == 'len':
                self.needs_runtime = True
                raw_list = self.builder.bitcast(text, self.type_map['pointer'])
                length = self.builder.call(
                    self.runtime_functions['uni_list_length'], [raw_list]
                )
                return self.builder.trunc(length, ir.IntType(32)), ir.IntType(32)
            if text_type != self.type_map['str']:
                self.errors.append("compile error: utf8_length expects a string.")
                return None, None
            return self.builder.call(self.utf8_length_function, [text]), ir.IntType(32)

        if name == 'read_file':
            if len(params) != 1:
                self.errors.append("compile error: read_file expects one path string.")
                return None, None
            if isinstance(params[0], stringLiteral):
                source_path = Path(params[0].value)
                if not source_path.is_absolute():
                    source_path = self.native_library_directory / source_path
                try:
                    contents = source_path.read_text(encoding='utf-8')
                except OSError as error:
                    self.errors.append(
                        f"compile error: read_file could not read '{source_path}': {error}."
                    )
                    return None, None
                global_string, _ = self.__convert_string(contents)
                return (
                    self.builder.bitcast(global_string, self.type_map['str']),
                    self.type_map['str'],
                )
            path, path_type = self.__resolve_value(params[0])
            if path_type != self.type_map['str']:
                self.errors.append("compile error: read_file expects a path string.")
                return None, None
            self.needs_runtime = True
            if self.read_file_function is None:
                self.read_file_function = self.__create_read_file(
                    self.type_map['str'],
                    ir.IntType(64),
                    self.type_map['int'],
                    ir.IntType(32 if os.name == 'nt' else 64),
                )
            return self.builder.call(self.read_file_function, [path]), self.type_map['str']

        if name == 'type_of':
            if len(params) != 1:
                self.errors.append("compile error: type_of expects one value.")
                return None, None
            if isinstance(params[0], nullLiteral):
                null_string, _ = self.__convert_string('null')
                return self.builder.bitcast(null_string, self.type_map['str']), self.type_map['str']
            value, value_type = self.__resolve_value(params[0])
            if value_type == self.value_type:
                self.needs_runtime = True
                value_pointer = self.builder.alloca(self.value_type)
                self.builder.store(value, value_pointer)
                return self.builder.call(
                    self.runtime_functions['uni_value_type_name'], [value_pointer]
                ), self.type_map['str']
            if isinstance(value_type, ir.IntType):
                type_name = 'bool' if value_type.width == 1 else f'i{value_type.width}'
            elif isinstance(value_type, (ir.FloatType, ir.DoubleType)):
                type_name = 'float' if isinstance(value_type, ir.FloatType) else 'f64'
            elif isinstance(value_type, ir.PointerType):
                type_name = 'string' if value_type == self.type_map['str'] else 'pointer'
            else:
                type_name = str(value_type)
            string_value, _ = self.__convert_string(type_name)
            return self.builder.bitcast(string_value, self.type_map['str']), self.type_map['str']

        if name == 'to_string':
            if len(params) != 1:
                self.errors.append("compile error: to_string expects one value.")
                return None, None
            if isinstance(params[0], nullLiteral):
                null_string, _ = self.__convert_string('null')
                return self.builder.bitcast(null_string, self.type_map['str']), self.type_map['str']
            value, value_type = self.__resolve_value(params[0])
            if value_type == self.value_type:
                self.needs_runtime = True
                value_pointer = self.builder.alloca(self.value_type)
                self.builder.store(value, value_pointer)
                return self.builder.call(
                    self.runtime_functions['uni_value_to_string'], [value_pointer]
                ), self.type_map['str']
            if value_type == self.type_map['str']:
                return value, self.type_map['str']
            if isinstance(value_type, ir.IntType) and value_type.width == 1:
                true_string, _ = self.__convert_string('true')
                false_string, _ = self.__convert_string('false')
                true_pointer = self.builder.bitcast(true_string, self.type_map['str'])
                false_pointer = self.builder.bitcast(false_string, self.type_map['str'])
                return self.builder.select(value, true_pointer, false_pointer), self.type_map['str']
            if isinstance(value_type, ir.IntType):
                format_string = '%lld' if value_type.width > 32 else '%d'
                if value_type.width < 32:
                    value = self.builder.sext(value, ir.IntType(32))
                elif value_type.width > 32:
                    value = self.builder.sext(value, ir.IntType(64))
            elif isinstance(value_type, ir.FloatType):
                format_string = '%g'
                value = self.builder.fpext(value, ir.DoubleType())
            elif isinstance(value_type, ir.DoubleType):
                format_string = '%g'
            else:
                self.errors.append(f"compile error: to_string does not support values of type {value_type}.")
                return None, None
            output = self.builder.call(
                self.env.lookup('malloc')[0],
                [ir.Constant(ir.IntType(64), 64)],
            )
            format_global, _ = self.__convert_string(format_string)
            format_pointer = self.builder.bitcast(format_global, self.type_map['str'])
            self.builder.call(
                self.env.lookup('sprint')[0],
                [output, format_pointer, value],
            )
            return output, self.type_map['str']

        if name in ('min', 'max'):
            if len(params) != 2:
                self.errors.append(f"compile error: {name} expects two numeric values.")
                return None, None
            left, left_type = self.__resolve_value(params[0])
            right, right_type = self.__resolve_value(params[1])
            if left_type != right_type or not isinstance(left_type, (ir.IntType, ir.FloatType, ir.DoubleType)):
                self.errors.append(f"compile error: {name} expects two values of the same numeric type.")
                return None, None
            if isinstance(left_type, ir.IntType):
                comparison = self.builder.icmp_signed('<' if name == 'min' else '>', left, right)
            else:
                comparison = self.builder.fcmp_ordered('<' if name == 'min' else '>', left, right)
            return self.builder.select(comparison, left, right), left_type

        if name == 'abs':
            if len(params) != 1:
                self.errors.append("compile error: abs expects one numeric value.")
                return None, None
            value, value_type = self.__resolve_value(params[0])
            if isinstance(value_type, ir.IntType):
                is_negative = self.builder.icmp_signed('<', value, ir.Constant(value_type, 0))
                negated = self.builder.sub(ir.Constant(value_type, 0), value)
                return self.builder.select(is_negative, negated, value), value_type
            if isinstance(value_type, ir.FloatType):
                is_negative = self.builder.fcmp_ordered('<', value, ir.Constant(value_type, 0.0))
                negated = self.builder.fsub(ir.Constant(value_type, 0.0), value)
                return self.builder.select(is_negative, negated, value), value_type
            if isinstance(value_type, ir.DoubleType):
                is_negative = self.builder.fcmp_ordered('<', value, ir.Constant(value_type, 0.0))
                negated = self.builder.fsub(ir.Constant(value_type, 0.0), value)
                return self.builder.select(is_negative, negated, value), value_type
            self.errors.append("compile error: abs expects a numeric value.")
            return None, None

        if name in ('round', 'floor', 'ceil'):
            if len(params) != 1:
                self.errors.append(f"compile error: {name} expects one floating-point value.")
                return None, None
            value, value_type = self.__resolve_value(params[0])
            if isinstance(value_type, ir.FloatType):
                value = self.builder.fpext(value, ir.DoubleType())
            elif not isinstance(value_type, ir.DoubleType):
                self.errors.append(f"compile error: {name} expects a floating-point value.")
                return None, None
            result = self.builder.call(self.math_functions[name], [value])
            if value_type == ir.FloatType():
                result = self.builder.fptrunc(result, ir.FloatType())
            return result, value_type

        self.errors.append(f"compile error: unknown runtime builtin {name}.")
        return None, None

    def __visit_list_builtin(
        self,
        name: str,
        params: list[expression],
    ) -> tuple[ir.Value, ir.Type]:
        expected_count = {'push': 2, 'pop': 1, 'get': 2, 'set': 3, 'list_length': 1}[name]
        if len(params) != expected_count:
            self.errors.append(f"compile error: {name} expects {expected_count} arguments.")
            return None, None

        list_value, list_type = self.__resolve_value(params[0])
        if list_type != self.list_pointer_type:
            self.errors.append(f"compile error: {name} expects a dynamic list as its first argument.")
            return None, None
        runtime_list = self.builder.bitcast(list_value, self.type_map['pointer'])
        self.needs_runtime = True

        if name == 'list_length':
            length = self.builder.call(
                self.runtime_functions['uni_list_length'], [runtime_list]
            )
            return self.builder.trunc(length, ir.IntType(32)), ir.IntType(32)

        if name in ('push', 'set'):
            value_index = 1 if name == 'push' else 2
            value, value_type = self.__resolve_value(params[value_index])
            boxed = self.__box_value(value, value_type, params[value_index])
            if boxed is None:
                return None, None
            value_pointer = self.builder.alloca(self.value_type)
            self.builder.store(boxed, value_pointer)

        if name in ('get', 'set'):
            index_index = 1
            index, index_type = self.__resolve_value(params[index_index])
            if not isinstance(index_type, ir.IntType):
                self.errors.append(f"compile error: {name} expects an integer index.")
                return None, None
            index = self.__integer_cast(index, index_type, ir.IntType(64))

        if name == 'push':
            status = self.builder.call(
                self.runtime_functions['uni_list_push'], [runtime_list, value_pointer]
            )
            return self.builder.icmp_signed('!=', status, ir.Constant(ir.IntType(32), 0)), ir.IntType(1)

        if name == 'set':
            status = self.builder.call(
                self.runtime_functions['uni_list_set'],
                [runtime_list, index, value_pointer],
            )
            return self.builder.icmp_signed('!=', status, ir.Constant(ir.IntType(32), 0)), ir.IntType(1)

        output = self.builder.alloca(self.value_type)
        self.builder.store(ir.Constant(self.value_type, None), output)
        if name == 'pop':
            runtime_name = 'uni_list_pop'
            arguments = [runtime_list, output]
        else:
            runtime_name = 'uni_list_get'
            arguments = [runtime_list, index, output]
        self.builder.call(self.runtime_functions[runtime_name], arguments)
        return self.builder.load(output), self.value_type

    def __visit_map_builtin(
        self,
        name: str,
        params: list[expression],
    ) -> tuple[ir.Value, ir.Type]:
        expected_count = 3 if name == 'map_set' else 2
        if len(params) != expected_count:
            self.errors.append(f"compile error: {name} expects {expected_count} arguments.")
            return None, None
        map_value, map_type = self.__resolve_value(params[0])
        key, key_type = self.__resolve_value(params[1])
        if map_type != self.map_pointer_type or key_type != self.type_map['str']:
            self.errors.append(f"compile error: {name} expects a map and a string key.")
            return None, None
        runtime_map = self.builder.bitcast(map_value, self.type_map['pointer'])
        self.needs_runtime = True

        if name == 'map_set':
            value, value_type = self.__resolve_value(params[2])
            boxed = self.__box_value(value, value_type, params[2])
            if boxed is None:
                return None, None
            value_pointer = self.builder.alloca(self.value_type)
            self.builder.store(boxed, value_pointer)
            status = self.builder.call(
                self.runtime_functions['uni_map_set'],
                [runtime_map, key, value_pointer],
            )
            return self.builder.icmp_signed('!=', status, ir.Constant(ir.IntType(32), 0)), ir.IntType(1)

        if name == 'map_has':
            status = self.builder.call(
                self.runtime_functions['uni_map_has'], [runtime_map, key]
            )
            return self.builder.icmp_signed('!=', status, ir.Constant(ir.IntType(32), 0)), ir.IntType(1)

        output = self.builder.alloca(self.value_type)
        self.builder.store(ir.Constant(self.value_type, None), output)
        self.builder.call(
            self.runtime_functions['uni_map_get'],
            [runtime_map, key, output],
        )
        return self.builder.load(output), self.value_type

    def __visit_object_builtin(
        self,
        name: str,
        params: list[expression],
    ) -> tuple[ir.Value, ir.Type]:
        expected_count = {
            'object_set': 3,
            'object_get': 2,
            'object_set_parent': 2,
            'object_add_child': 3,
        }[name]
        if len(params) != expected_count:
            self.errors.append(f"compile error: {name} expects {expected_count} arguments.")
            return None, None

        first, first_type = self.__resolve_value(params[0])
        if first_type != self.object_pointer_type:
            self.errors.append(f"compile error: {name} expects an object as its first argument.")
            return None, None
        first_pointer = self.builder.bitcast(first, self.type_map['pointer'])
        self.needs_runtime = True

        if name in ('object_set_parent', 'object_add_child'):
            second, second_type = self.__resolve_value(params[-1])
            if second_type != self.object_pointer_type:
                self.errors.append(f"compile error: {name} expects an object as its last argument.")
                return None, None
            second_pointer = self.builder.bitcast(second, self.type_map['pointer'])
            if name == 'object_set_parent':
                status = self.builder.call(
                    self.runtime_functions['uni_object_set_parent'],
                    [first_pointer, second_pointer],
                )
            else:
                field, field_type = self.__resolve_value(params[1])
                if field_type != self.type_map['str']:
                    self.errors.append("compile error: object_add_child expects a string field name.")
                    return None, None
                status = self.builder.call(
                    self.runtime_functions['uni_object_add_child'],
                    [first_pointer, field, second_pointer],
                )
            return self.builder.icmp_signed('!=', status, ir.Constant(ir.IntType(32), 0)), ir.IntType(1)

        key, key_type = self.__resolve_value(params[1])
        if key_type != self.type_map['str']:
            self.errors.append(f"compile error: {name} expects a string field name.")
            return None, None

        if name == 'object_set':
            value, value_type = self.__resolve_value(params[2])
            boxed = self.__box_value(value, value_type, params[2])
            if boxed is None:
                return None, None
            value_pointer = self.builder.alloca(self.value_type)
            self.builder.store(boxed, value_pointer)
            status = self.builder.call(
                self.runtime_functions['uni_object_set'],
                [first_pointer, key, value_pointer],
            )
            return self.builder.icmp_signed('!=', status, ir.Constant(ir.IntType(32), 0)), ir.IntType(1)

        output = self.builder.alloca(self.value_type)
        self.builder.store(ir.Constant(self.value_type, None), output)
        self.builder.call(
            self.runtime_functions['uni_object_get'],
            [first_pointer, key, output],
        )
        return self.builder.load(output), self.value_type

    def __integer_cast(
        self,
        value: ir.Value,
        value_type: ir.IntType,
        target_type: ir.IntType,
    ) -> ir.Value:
        if value_type.width < target_type.width:
            return self.builder.sext(value, target_type)
        if value_type.width > target_type.width:
            return self.builder.trunc(value, target_type)
        return value

    def __box_value(self, value: ir.Value, value_type: ir.Type, node: expression = None) -> ir.Value:
        if value_type == self.value_type:
            return value

        value_tag = 0
        integer_payload = ir.Constant(ir.IntType(64), 0)
        float_payload = ir.Constant(ir.DoubleType(), 0.0)
        pointer_payload = ir.Constant(self.type_map['pointer'], None)

        if isinstance(node, nullLiteral) or (
            isinstance(value, ir.Constant)
            and isinstance(value.type, ir.PointerType)
            and value.constant is None
        ):
            pass

        elif isinstance(value_type, ir.IdentifiedStructType):
            value_tag = 5
            struct_size = self.__sizeof_type(value_type)
            raw_struct_ptr = self.builder.call(
                self.env.lookup('malloc')[0],
                [ir.Constant(ir.IntType(64), struct_size)],
            )
            struct_ptr = self.builder.bitcast(
                raw_struct_ptr, ir.PointerType(value_type)
            )
            self.builder.store(value, struct_ptr)
            pointer_payload = self.builder.bitcast(struct_ptr, self.type_map['pointer'])

        elif isinstance(value_type, ir.IntType) and value_type.width == 1:
            value_tag = 1
            integer_payload = self.builder.zext(value, ir.IntType(64))
        elif isinstance(value_type, ir.IntType):
            value_tag = 2
            integer_payload = self.__coerce_value(value, value_type, ir.IntType(64))
        elif isinstance(value_type, ir.FloatType):
            value_tag = 3
            float_payload = self.builder.fpext(value, ir.DoubleType())
        elif isinstance(value_type, ir.DoubleType):
            value_tag = 3
            float_payload = value
        elif isinstance(value_type, ir.PointerType):
            if value_type == self.list_pointer_type:
                value_tag = 6
            elif value_type == self.map_pointer_type:
                value_tag = 7
            elif value_type == self.object_pointer_type:
                value_tag = 8
            elif isinstance(value_type.pointee, ir.FunctionType):
                value_tag = 9
            elif value_type == self.type_map['str']:
                value_tag = 4
            else:
                value_tag = 5
            pointer_payload = self.builder.bitcast(value, self.type_map['pointer'])
        else:
            self.errors.append(f"compile error: values of type {value_type} cannot be boxed.")
            return None

        boxed = ir.Constant(self.value_type, None)
        boxed = self.builder.insert_value(boxed, ir.Constant(ir.IntType(32), value_tag), 0)
        boxed = self.builder.insert_value(boxed, ir.Constant(ir.IntType(32), 0), 1)
        boxed = self.builder.insert_value(boxed, integer_payload, 2)
        boxed = self.builder.insert_value(boxed, float_payload, 3)
        boxed = self.builder.insert_value(boxed, pointer_payload, 4)
        return boxed

    def __coerce_value(
        self,
        value: ir.Value,
        value_type: ir.Type,
        target_type: ir.Type,
    ) -> ir.Value | None:
        if value_type == target_type:
            return value
        if target_type == self.value_type:
            return self.__box_value(value, value_type)
        if value_type == self.value_type:
            tag = self.builder.extract_value(value, 0)
            integer_payload = self.builder.extract_value(value, 2)
            float_payload = self.builder.extract_value(value, 3)
            pointer_payload = self.builder.extract_value(value, 4)
            
            if isinstance(target_type, ir.IdentifiedStructType):
                struct_ptr = self.builder.bitcast(
                    pointer_payload, ir.PointerType(target_type)
                )
                return self.builder.load(struct_ptr)

            if isinstance(target_type, ir.IntType):
                from_integer = self.__coerce_value(
                    integer_payload, ir.IntType(64), target_type
                )
                from_float = self.builder.fptosi(float_payload, target_type)
                is_float = self.builder.icmp_unsigned('==', tag, ir.Constant(ir.IntType(32), 3))
                return self.builder.select(is_float, from_float, from_integer)
            if isinstance(target_type, (ir.FloatType, ir.DoubleType)):
                from_integer = self.builder.sitofp(integer_payload, target_type)
                from_float = self.__coerce_value(float_payload, ir.DoubleType(), target_type)
                is_float = self.builder.icmp_unsigned('==', tag, ir.Constant(ir.IntType(32), 3))
                return self.builder.select(is_float, from_float, from_integer)
            if isinstance(target_type, ir.PointerType):
                return self.builder.bitcast(pointer_payload, target_type)
            return None
        if isinstance(value_type, ir.IntType) and isinstance(target_type, ir.IntType):
            if value_type.width < target_type.width:
                if value_type.width == 1:
                    return self.builder.zext(value, target_type)
                return self.builder.sext(value, target_type)
            return self.builder.trunc(value, target_type)
        if isinstance(value_type, ir.IntType) and isinstance(target_type, (ir.FloatType, ir.DoubleType)):
            if value_type.width == 1:
                return self.builder.uitofp(value, target_type)
            return self.builder.sitofp(value, target_type)
        if isinstance(value_type, (ir.FloatType, ir.DoubleType)) and isinstance(target_type, ir.IntType):
            return self.builder.fptosi(value, target_type)
        if isinstance(value_type, ir.FloatType) and isinstance(target_type, ir.DoubleType):
            return self.builder.fpext(value, target_type)
        if isinstance(value_type, ir.DoubleType) and isinstance(target_type, ir.FloatType):
            return self.builder.fptrunc(value, target_type)
        if isinstance(value_type, ir.PointerType) and isinstance(target_type, ir.PointerType):
            return self.builder.bitcast(value, target_type)
        return None

    def __sizeof_type(self, value_type: ir.Type) -> int:
        return self.__layout_type(value_type)[0]

    def __lookup_type(self, type_name: str) -> ir.Type | None:
        if type_name.startswith("Result<") and type_name.endswith(">"):
            return self.value_type
        canonical_name = TYPE_ALIASES.get(type_name, type_name)
        return self.type_map.get(canonical_name)

    def __layout_type(self, value_type: ir.Type) -> tuple[int, int]:
        if isinstance(value_type, ir.IntType):
            size = max(1, (value_type.width + 7) // 8)
            alignment = min(16, 1 << (size - 1).bit_length())
            return size, alignment
        if isinstance(value_type, ir.FloatType):
            return 4, 4
        if isinstance(value_type, ir.DoubleType):
            return 8, 8
        if isinstance(value_type, ir.PointerType):
            pointer_size = pystruct.calcsize("P")
            return pointer_size, pointer_size
        if isinstance(value_type, ir.ArrayType):
            element_size, element_alignment = self.__layout_type(value_type.element)
            return element_size * value_type.count, element_alignment
        if isinstance(value_type, ir.IdentifiedStructType):
            fields = self.struct_fields.get(value_type.name.removeprefix("unistack."))
            if fields is None:
                raise ValueError(f"cannot determine allocation size of {value_type.name}")
            size = 0
            alignment = 1
            for _, field_type in fields:
                field_size, field_alignment = self.__layout_type(field_type)
                size = (size + field_alignment - 1) // field_alignment * field_alignment
                size += field_size
                alignment = max(alignment, field_alignment)
            return (size + alignment - 1) // alignment * alignment, alignment
        raise ValueError(f"cannot determine allocation size of {value_type}")

    def __visit_prefix_expression(self, node: prefixexpression) -> tuple[ir.Value, ir.Type]:
        operator: str = node.operator
        right_node:expression = node.right_node
        right_value, right_type = self.__resolve_value(right_node)

        type = None
        value = None
        if isinstance(right_type, (ir.FloatType, ir.DoubleType)):
            type = right_type
            match operator:
                case '-':
                    value = self.builder.fmul(right_value, ir.Constant(right_type, -1.0))
                case '!':
                    value = self.builder.fcmp_ordered(
                        '==', right_value, ir.Constant(right_type, 0.0)
                    )
                    type = ir.IntType(1)
        elif isinstance(right_type, ir.IntType):
            type = right_type
            match operator:
                case '-':
                    value = self.builder.sub(ir.Constant(right_type, 0), right_value)
                case '!':
                    value = self.builder.icmp_signed(
                        '==', right_value, ir.Constant(right_type, 0)
                    )
                    type = ir.IntType(1)

        return value, type

    def __visit_postfix_expression(self, node: expression) -> None:
        left_node: Identifierliteral = node.left_node
        operator: str = node.operator

        if self.env.lookup(left_node.value) is None:
            self.errors.append(f"compile error: identifier {left_node.value} has no been declared before it was used in postfixexpression.")
            return

        var_ptr, _ = self.env.lookup(left_node.value)
        orig_value = self.builder.load(var_ptr)

        value = None
        match operator:
            case '++':
                if isinstance(orig_value.type, ir.IntType):
                    value = self.builder.add(orig_value, ir.Constant(orig_value.type, 1))
                elif isinstance(orig_value.type, (ir.FloatType, ir.DoubleType)):
                    value = self.builder.fadd(orig_value, ir.Constant(orig_value.type, 1.0))
            case '--':
                if isinstance(orig_value.type, ir.IntType):
                    value = self.builder.sub(orig_value, ir.Constant(orig_value.type, 1))
                elif isinstance(orig_value.type, (ir.FloatType, ir.DoubleType)):
                    value = self.builder.fsub(orig_value, ir.Constant(orig_value.type, 1.0))

        if value is None:
            self.errors.append(f"compile error: unsupported postfix operation {operator}.")
            return
        self.builder.store(value, var_ptr)
        
    def __resolve_value(self, node: expression) -> tuple[ir.Value, ir.Type]:
        if node is None:
            return None, None

        match node.type():
            case NodeType.integerliteral:
                node = node
                value, type = node.value, self.type_map['int']
                return ir.Constant(type, value), type
            case NodeType.floatliteral:
                node = node
                value, type = node.value, self.type_map['float'     ]
                return ir.Constant(type, value), type

            case NodeType.IdentifierLiteral:
                node: Identifierliteral = node
                binding = self.env.lookup(node.value)
                if binding is None:
                    self.errors.append(f"compile error: identifier {node.value} has not been declared.")
                    return None, None
                ptr, type = binding
                if isinstance(ptr, ir.Function):
                    return ptr, ptr.type
                return self.builder.load(ptr), type
            case NodeType.booleanLiteral:
                node: booleanLiteral = node
                return ir.Constant(ir.IntType(1), 1 if node.value else 0), ir.IntType(1)

            case NodeType.nullLiteral:
                null_type = self.type_map['pointer']
                return ir.Constant(null_type, None), null_type

            case NodeType.stringLiteral:
                node: stringLiteral = node
                global_str, _ = self.__convert_string(node.value)
                c_str = self.builder.bitcast(global_str, ir.IntType(8).as_pointer())
                return c_str, self.type_map['str']

            case NodeType.structliteral:
                return self.__visit_struct_literal(node)
            case NodeType.memberexpression:
                ptr, value_type = self.__resolve_address(node)
                if ptr is None:
                    return None, None
                return self.builder.load(ptr), value_type
            case NodeType.arrayliteral:
                return self.__visit_array_literal(node)
            case NodeType.arrayindexexpression:
                return self.__visit_array_index_expression(node)
            
            #expression values
            case NodeType.in_fix_expression:
                return self.__visit_infix_expression(node)
            case NodeType.callexpression:
                return self.__visit_call_expression(node)
            case NodeType.prefixexpression:
                return self.__visit_prefix_expression(node)
            
        return None, None

    def __convert_string(self, string: str) -> tuple[ir.Constant, ir.ArrayType]:
        string = string.replace("\\n", "\n")

        encoded_bytes = f"{string}\0".encode("utf-8")

        fmt: str = f"{string}\0"
        c_fmt: ir.Constant = ir.Constant(
        ir.ArrayType(ir.IntType(8),len(encoded_bytes)), 
        bytearray(encoded_bytes)
        )

        global_fmt = ir.GlobalVariable(self.module, c_fmt.type, name=f'__str__{self.__increment_counter()}')
        global_fmt.linkage = 'internal'
        global_fmt.global_constant = False
        global_fmt.initializer = c_fmt

        return global_fmt, global_fmt.type

    def builtin_printf(self,params: list[ir.Instruction], return_type: ir.Type) -> None:
        rest_params = params[1:] 

        if not rest_params:
            puts_func, _ = self.env.lookup('puts')
            val = params[0]
            val_type = return_type
            if val_type == self.value_type:
                self.needs_runtime = True
                val_ptr = self.builder.alloca(self.value_type)
                self.builder.store(val, val_ptr)
                str_val = self.builder.call(
                    self.runtime_functions['uni_value_to_string'], [val_ptr]
                )
                return self.builder.call(puts_func, [str_val])
            coerced = self.__coerce_value(val, val_type, ir.IntType(8).as_pointer())
            if coerced is not None:
                return self.builder.call(puts_func, [coerced])
            fmt_arg = self.builder.bitcast(
                val.operands[0], ir.IntType(8).as_pointer()
            )
            return self.builder.call(puts_func, [fmt_arg])

        func, _ = self.env.lookup('print')

        c_str = self.builder.alloca(return_type)
        self.builder.store(params[0], c_str)

        if isinstance(params[0], ir.LoadInstr):
            c_fmt: ir.LoadInstr = params[0]
            g_var_ptr = c_fmt.operands[0]
            string_val = self.builder.load(g_var_ptr)
            fmt_arg = self.builder.bitcast(string_val, ir.IntType(8).as_pointer())
            return self.builder.call(func, [fmt_arg, *rest_params])
        else:
            fmt_arg = self.builder.bitcast(self.module.get_global(f"__str__{self.counter}"), ir.IntType(8).as_pointer())

            return self.builder.call(func, [fmt_arg, *rest_params])