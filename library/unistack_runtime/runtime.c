#include <ctype.h>
#include <errno.h>
#include <inttypes.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum {
    UNI_NULL = 0,
    UNI_BOOL = 1,
    UNI_INT = 2,
    UNI_FLOAT = 3,
    UNI_STRING = 4,
    UNI_POINTER = 5,
    UNI_LIST = 6,
    UNI_MAP = 7,
    UNI_OBJECT = 8,
    UNI_FUNCTION = 9
};

typedef struct {
    int32_t type;
    int32_t reserved;
    int64_t integer;
    double real;
    void *pointer;
} UniValue;

typedef struct {
    size_t length;
    size_t capacity;
    UniValue *items;
} UniList;

typedef struct UniEntry {
    char *key;
    UniValue value;
    struct UniEntry *next;
} UniEntry;

typedef struct UniMap {
    UniEntry *entries;
    struct UniMap *parent;
    int is_object;
} UniMap;

typedef struct {
    int32_t is_ok;
    UniValue value;
} UniResult;

typedef struct {
    char *data;
    size_t length;
    size_t capacity;
    int failed;
} UniBuffer;

static UniList **lists;
static size_t list_count;
static UniMap **maps;
static size_t map_count;
static UniResult **results;
static size_t result_count;
static char **strings;
static size_t string_count;
static int shutdown_done;
static char runtime_error[160];

void uni_error_clear(void) {
    runtime_error[0] = '\0';
}

int32_t uni_error_has(void) {
    return runtime_error[0] != '\0';
}

const char *uni_error_get(void) {
    return runtime_error;
}

void uni_error_set(const char *message) {
    if (!runtime_error[0]) {
        snprintf(runtime_error, sizeof(runtime_error), "%s", message);
    }
}

#define set_runtime_error uni_error_set

static int track_result(UniResult *result) {
    UniResult **next = (UniResult **)realloc(
        results, (result_count + 1) * sizeof(UniResult *)
    );
    if (!next) return 0;
    results = next;
    results[result_count++] = result;
    shutdown_done = 0;
    return 1;
}

static char *copy_string(const char *text, size_t length) {
    char *copy = (char *)malloc(length + 1);
    if (!copy) return NULL;
    memcpy(copy, text, length);
    copy[length] = '\0';
    return copy;
}

static int track_string(char *text) {
    char **next = (char **)realloc(strings, (string_count + 1) * sizeof(char *));
    if (!next) return 0;
    strings = next;
    strings[string_count++] = text;
    shutdown_done = 0;
    return 1;
}

char *uni_utf8_slice(const char *text, int64_t start, int64_t length) {
    const unsigned char *cursor;
    const unsigned char *begin;
    int64_t codepoints = 0;
    size_t byte_length;
    char *result;

    if (!text) return NULL;
    if (start < 0) start = 0;
    if (length < 0) length = 0;

    cursor = (const unsigned char *)text;
    while (*cursor && codepoints < start) {
        if ((*cursor & 0xC0) != 0x80) ++codepoints;
        ++cursor;
    }
    while (*cursor && (*cursor & 0xC0) == 0x80) ++cursor;
    begin = cursor;
    codepoints = 0;
    while (*cursor && codepoints < length) {
        if ((*cursor & 0xC0) != 0x80) ++codepoints;
        ++cursor;
    }
    while (*cursor && (*cursor & 0xC0) == 0x80) ++cursor;

    byte_length = (size_t)(cursor - begin);
    result = copy_string((const char *)begin, byte_length);
    if (!result) return NULL;
    if (!track_string(result)) {
        free(result);
        return NULL;
    }
    return result;
}

char *uni_error_take(void) {
    char *message = copy_string(runtime_error, strlen(runtime_error));
    if (!message) return NULL;
    if (!track_string(message)) {
        free(message);
        return NULL;
    }
    uni_error_clear();
    return message;
}

static int track_list(UniList *list) {
    UniList **next = (UniList **)realloc(lists, (list_count + 1) * sizeof(UniList *));
    if (!next) return 0;
    lists = next;
    lists[list_count++] = list;
    shutdown_done = 0;
    return 1;
}

static int track_map(UniMap *map) {
    UniMap **next = (UniMap **)realloc(maps, (map_count + 1) * sizeof(UniMap *));
    if (!next) return 0;
    maps = next;
    maps[map_count++] = map;
    shutdown_done = 0;
    return 1;
}

void uni_runtime_shutdown(void) {
    size_t i;
    if (shutdown_done) return;
    shutdown_done = 1;
    for (i = 0; i < list_count; ++i) {
        free(lists[i]->items);
        free(lists[i]);
    }
    for (i = 0; i < map_count; ++i) {
        UniEntry *entry = maps[i]->entries;
        while (entry) {
            UniEntry *next = entry->next;
            free(entry->key);
            free(entry);
            entry = next;
        }
        free(maps[i]);
    }
    for (i = 0; i < result_count; ++i) free(results[i]);
    for (i = 0; i < string_count; ++i) free(strings[i]);
    free(lists);
    free(maps);
    free(results);
    free(strings);
    lists = NULL;
    maps = NULL;
    results = NULL;
    strings = NULL;
    list_count = map_count = result_count = string_count = 0;
}

void uni_free(void *pointer) {
    size_t i;
    if (!pointer) return;
    for (i = 0; i < list_count; ++i) {
        if (lists[i] == pointer) {
            free(lists[i]->items);
            free(lists[i]);
            lists[i] = lists[--list_count];
            return;
        }
    }
    for (i = 0; i < map_count; ++i) {
        if (maps[i] == pointer) {
            UniEntry *entry = maps[i]->entries;
            while (entry) {
                UniEntry *next = entry->next;
                free(entry->key);
                free(entry);
                entry = next;
            }
            free(maps[i]);
            maps[i] = maps[--map_count];
            return;
        }
    }
    for (i = 0; i < result_count; ++i) {
        if (results[i] == pointer) {
            free(results[i]);
            results[i] = results[--result_count];
            return;
        }
    }
    for (i = 0; i < string_count; ++i) {
        if (strings[i] == pointer) {
            free(strings[i]);
            strings[i] = strings[--string_count];
            return;
        }
    }
    free(pointer);
}

static void ensure_shutdown_handler(void) {
    static int registered;
    if (!registered) {
        if (atexit(uni_runtime_shutdown) == 0) registered = 1;
    }
}

void *uni_list_new(void) {
    UniList *list = (UniList *)calloc(1, sizeof(UniList));
    if (!list) return NULL;
    if (!track_list(list)) {
        free(list);
        return NULL;
    }
    ensure_shutdown_handler();
    return list;
}

int32_t uni_list_push(void *handle, const UniValue *value) {
    UniList *list = (UniList *)handle;
    UniValue *items;
    size_t capacity;
    if (!list || !value) {
        set_runtime_error("invalid list or value");
        return 0;
    }
    if (list->length == list->capacity) {
        capacity = list->capacity ? list->capacity * 2 : 8;
        if (capacity < list->capacity || capacity > SIZE_MAX / sizeof(UniValue)) {
            set_runtime_error("list capacity overflow");
            return 0;
        }
        items = (UniValue *)realloc(list->items, capacity * sizeof(UniValue));
        if (!items) {
            set_runtime_error("out of memory growing list");
            return 0;
        }
        list->items = items;
        list->capacity = capacity;
    }
    list->items[list->length++] = *value;
    return 1;
}

int32_t uni_list_pop(void *handle, UniValue *output) {
    UniList *list = (UniList *)handle;
    if (!list || !output || list->length == 0) {
        set_runtime_error("cannot pop from an empty list");
        return 0;
    }
    *output = list->items[--list->length];
    memset(&list->items[list->length], 0, sizeof(UniValue));
    return 1;
}

int32_t uni_list_get(void *handle, int64_t index, UniValue *output) {
    UniList *list = (UniList *)handle;
    if (!list || !output || index < 0 || (uint64_t)index >= list->length) {
        set_runtime_error("list index out of range");
        return 0;
    }
    *output = list->items[(size_t)index];
    return 1;
}

int32_t uni_list_set(void *handle, int64_t index, const UniValue *value) {
    UniList *list = (UniList *)handle;
    if (!list || !value || index < 0 || (uint64_t)index >= list->length) {
        set_runtime_error("list index out of range");
        return 0;
    }
    list->items[(size_t)index] = *value;
    return 1;
}

int64_t uni_list_length(void *handle) {
    UniList *list = (UniList *)handle;
    return list ? (int64_t)list->length : 0;
}

void *uni_map_new(void) {
    UniMap *map = (UniMap *)calloc(1, sizeof(UniMap));
    if (!map) return NULL;
    if (!track_map(map)) {
        free(map);
        return NULL;
    }
    ensure_shutdown_handler();
    return map;
}

void *uni_object_new(void) {
    UniMap *object = (UniMap *)uni_map_new();
    if (object) object->is_object = 1;
    return object;
}

static UniEntry *find_entry(UniMap *map, const char *key) {
    UniEntry *entry;
    for (entry = map ? map->entries : NULL; entry; entry = entry->next) {
        if (strcmp(entry->key, key) == 0) return entry;
    }
    return NULL;
}

static int32_t set_entry(UniMap *map, const char *key, const UniValue *value) {
    UniEntry *entry;
    if (!map || !key || !value) {
        set_runtime_error("invalid map, key, or value");
        return 0;
    }
    entry = find_entry(map, key);
    if (!entry) {
        entry = (UniEntry *)calloc(1, sizeof(UniEntry));
        if (!entry) {
            set_runtime_error("out of memory adding map entry");
            return 0;
        }
        entry->key = copy_string(key, strlen(key));
        if (!entry->key) {
            free(entry);
            set_runtime_error("out of memory copying map key");
            return 0;
        }
        entry->next = map->entries;
        map->entries = entry;
    }
    entry->value = *value;
    return 1;
}

static int32_t get_entry(UniMap *map, const char *key, UniValue *output) {
    UniEntry *entry;
    for (; map; map = map->parent) {
        entry = find_entry(map, key);
        if (entry) {
            *output = entry->value;
            return 1;
        }
    }
    if (output) memset(output, 0, sizeof(UniValue));
    set_runtime_error("map key not found");
    return 0;
}

int32_t uni_map_set(void *handle, const char *key, const UniValue *value) {
    return set_entry((UniMap *)handle, key, value);
}

int32_t uni_map_get(void *handle, const char *key, UniValue *output) {
    return get_entry((UniMap *)handle, key, output);
}

int32_t uni_map_has(void *handle, const char *key) {
    return find_entry((UniMap *)handle, key) != NULL;
}

int64_t uni_map_length(void *handle) {
    UniEntry *entry;
    int64_t count = 0;
    for (entry = ((UniMap *)handle) ? ((UniMap *)handle)->entries : NULL; entry; entry = entry->next) {
        ++count;
    }
    return count;
}

const char *uni_map_key_at(void *handle, int64_t index) {
    UniEntry *entry;
    if (index < 0) return NULL;
    for (entry = ((UniMap *)handle) ? ((UniMap *)handle)->entries : NULL; entry; entry = entry->next) {
        if (index-- == 0) return entry->key;
    }
    return NULL;
}

int32_t uni_object_set(void *handle, const char *key, const UniValue *value) {
    UniMap *object = (UniMap *)handle;
    return object && object->is_object ? set_entry(object, key, value) : 0;
}

int32_t uni_object_get(void *handle, const char *key, UniValue *output) {
    UniMap *object = (UniMap *)handle;
    return object && object->is_object ? get_entry(object, key, output) : 0;
}

int32_t uni_object_set_parent(void *child_handle, void *parent_handle) {
    UniMap *child = (UniMap *)child_handle;
    UniMap *parent = (UniMap *)parent_handle;
    UniMap *ancestor;
    if (!child || !parent || !child->is_object || !parent->is_object || child == parent) return 0;
    for (ancestor = parent; ancestor; ancestor = ancestor->parent) {
        if (ancestor == child) return 0;
    }
    child->parent = parent;
    return 1;
}

int32_t uni_object_add_child(void *parent_handle, const char *field, void *child_handle) {
    UniValue value;
    if (!child_handle) return 0;
    memset(&value, 0, sizeof(value));
    value.type = UNI_OBJECT;
    value.pointer = child_handle;
    if (!uni_object_set(parent_handle, field, &value)) return 0;
    return uni_object_set_parent(child_handle, parent_handle);
}

static int buffer_reserve(UniBuffer *buffer, size_t extra) {
    size_t needed;
    size_t capacity;
    char *next;
    if (buffer->failed || extra > SIZE_MAX - buffer->length - 1) return 0;
    needed = buffer->length + extra + 1;
    if (needed <= buffer->capacity) return 1;
    capacity = buffer->capacity ? buffer->capacity : 64;
    while (capacity < needed) {
        if (capacity > SIZE_MAX / 2) {
            capacity = needed;
            break;
        }
        capacity *= 2;
    }
    next = (char *)realloc(buffer->data, capacity);
    if (!next) {
        buffer->failed = 1;
        return 0;
    }
    buffer->data = next;
    buffer->capacity = capacity;
    return 1;
}

static void buffer_append_n(UniBuffer *buffer, const char *text, size_t length) {
    if (!buffer_reserve(buffer, length)) return;
    memcpy(buffer->data + buffer->length, text, length);
    buffer->length += length;
    buffer->data[buffer->length] = '\0';
}

static void buffer_append(UniBuffer *buffer, const char *text) {
    buffer_append_n(buffer, text, strlen(text));
}

static void json_append_string(UniBuffer *buffer, const char *text) {
    const unsigned char *cursor = (const unsigned char *)text;
    buffer_append(buffer, "\"");
    while (*cursor && !buffer->failed) {
        char escape[7];
        switch (*cursor) {
            case '"': buffer_append(buffer, "\\\""); break;
            case '\\': buffer_append(buffer, "\\\\"); break;
            case '\b': buffer_append(buffer, "\\b"); break;
            case '\f': buffer_append(buffer, "\\f"); break;
            case '\n': buffer_append(buffer, "\\n"); break;
            case '\r': buffer_append(buffer, "\\r"); break;
            case '\t': buffer_append(buffer, "\\t"); break;
            default:
                if (*cursor < 0x20) {
                    snprintf(escape, sizeof(escape), "\\u%04x", (unsigned)*cursor);
                    buffer_append(buffer, escape);
                } else {
                    buffer_append_n(buffer, (const char *)cursor, 1);
                }
        }
        ++cursor;
    }
    buffer_append(buffer, "\"");
}

static void json_encode_value(UniBuffer *buffer, const UniValue *value, unsigned depth) {
    char number[64];
    if (!value || depth > 128) {
        buffer_append(buffer, "null");
        return;
    }
    switch (value->type) {
        case UNI_NULL:
            buffer_append(buffer, "null");
            break;
        case UNI_BOOL:
            buffer_append(buffer, value->integer ? "true" : "false");
            break;
        case UNI_INT:
            snprintf(number, sizeof(number), "%" PRId64, value->integer);
            buffer_append(buffer, number);
            break;
        case UNI_FLOAT:
            if (!isfinite(value->real)) {
                buffer_append(buffer, "null");
            } else {
                snprintf(number, sizeof(number), "%.17g", value->real);
                buffer_append(buffer, number);
            }
            break;
        case UNI_STRING:
            json_append_string(buffer, value->pointer ? (const char *)value->pointer : "");
            break;
        case UNI_LIST: {
            UniList *list = (UniList *)value->pointer;
            size_t i;
            buffer_append(buffer, "[");
            for (i = 0; list && i < list->length; ++i) {
                if (i) buffer_append(buffer, ",");
                json_encode_value(buffer, &list->items[i], depth + 1);
            }
            buffer_append(buffer, "]");
            break;
        }
        case UNI_MAP:
        case UNI_OBJECT: {
            UniMap *map = (UniMap *)value->pointer;
            UniEntry *entry;
            int first = 1;
            buffer_append(buffer, "{");
            for (entry = map ? map->entries : NULL; entry; entry = entry->next) {
                if (!first) buffer_append(buffer, ",");
                first = 0;
                json_append_string(buffer, entry->key);
                buffer_append(buffer, ":");
                json_encode_value(buffer, &entry->value, depth + 1);
            }
            buffer_append(buffer, "}");
            break;
        }
        case 10: {
            UniResult *result = (UniResult *)value->pointer;
            if (!result) {
                buffer_append(buffer, "null");
                break;
            }
            buffer_append(buffer, "{\"ok\":");
            buffer_append(buffer, result->is_ok ? "true,\"value\":" : "false,\"error\":");
            json_encode_value(buffer, &result->value, depth + 1);
            buffer_append(buffer, "}");
            break;
        }
        default:
            buffer_append(buffer, "null");
            break;
    }
}

char *uni_value_to_string(const UniValue *value) {
    UniBuffer buffer = {0};
    char number[96];
    if (!value) return NULL;
    switch (value->type) {
        case UNI_NULL: buffer_append(&buffer, "null"); break;
        case UNI_BOOL: buffer_append(&buffer, value->integer ? "true" : "false"); break;
        case UNI_INT:
            snprintf(number, sizeof(number), "%" PRId64, value->integer);
            buffer_append(&buffer, number);
            break;
        case UNI_FLOAT:
            snprintf(number, sizeof(number), "%.17g", value->real);
            buffer_append(&buffer, number);
            break;
        case UNI_STRING:
            buffer_append(&buffer, value->pointer ? (const char *)value->pointer : "");
            break;
        case UNI_LIST:
        case UNI_MAP:
        case UNI_OBJECT:
        case 10:
            json_encode_value(&buffer, value, 0);
            break;
        case UNI_POINTER:
            snprintf(number, sizeof(number), "%p", value->pointer);
            buffer_append(&buffer, number);
            break;
        case UNI_FUNCTION: buffer_append(&buffer, "<function>"); break;
        default: buffer_append(&buffer, "<unknown>"); break;
    }
    if (buffer.failed) {
        free(buffer.data);
        return NULL;
    }
    if (!buffer.data) buffer.data = copy_string("", 0);
    if (!buffer.data || !track_string(buffer.data)) {
        free(buffer.data);
        return NULL;
    }
    return buffer.data;
}

const char *uni_value_type_name(const UniValue *value) {
    if (!value) return "null";
    switch (value->type) {
        case UNI_NULL: return "null";
        case UNI_BOOL: return "bool";
        case UNI_INT: return "int";
        case UNI_FLOAT: return "float";
        case UNI_STRING: return "string";
        case UNI_POINTER: return "pointer";
        case UNI_LIST: return "list";
        case UNI_MAP: return "map";
        case UNI_OBJECT: return "object";
        case UNI_FUNCTION: return "function";
        case 10: return "result";
        default: return "unknown";
    }
}

char *uni_json_encode(const UniValue *value) {
    UniBuffer buffer = {0};
    json_encode_value(&buffer, value, 0);
    if (buffer.failed) {
        free(buffer.data);
        return NULL;
    }
    if (!buffer.data) buffer.data = copy_string("", 0);
    if (!buffer.data || !track_string(buffer.data)) {
        free(buffer.data);
        return NULL;
    }
    return buffer.data;
}

typedef struct {
    const char *cursor;
    unsigned depth;
    int failed;
} JsonParser;

static void json_skip_space(JsonParser *parser) {
    while (isspace((unsigned char)*parser->cursor)) ++parser->cursor;
}

static int hex_value(char value) {
    if (value >= '0' && value <= '9') return value - '0';
    if (value >= 'a' && value <= 'f') return value - 'a' + 10;
    if (value >= 'A' && value <= 'F') return value - 'A' + 10;
    return -1;
}

static size_t append_utf8(char *output, uint32_t codepoint) {
    if (codepoint <= 0x7F) {
        output[0] = (char)codepoint;
        return 1;
    }
    if (codepoint <= 0x7FF) {
        output[0] = (char)(0xC0 | (codepoint >> 6));
        output[1] = (char)(0x80 | (codepoint & 0x3F));
        return 2;
    }
    if (codepoint <= 0xFFFF) {
        output[0] = (char)(0xE0 | (codepoint >> 12));
        output[1] = (char)(0x80 | ((codepoint >> 6) & 0x3F));
        output[2] = (char)(0x80 | (codepoint & 0x3F));
        return 3;
    }
    if (codepoint <= 0x10FFFF) {
        output[0] = (char)(0xF0 | (codepoint >> 18));
        output[1] = (char)(0x80 | ((codepoint >> 12) & 0x3F));
        output[2] = (char)(0x80 | ((codepoint >> 6) & 0x3F));
        output[3] = (char)(0x80 | (codepoint & 0x3F));
        return 4;
    }
    return 0;
}

static char *json_parse_string(JsonParser *parser) {
    UniBuffer buffer = {0};
    if (*parser->cursor != '"') {
        parser->failed = 1;
        return NULL;
    }
    ++parser->cursor;
    while (*parser->cursor && *parser->cursor != '"' && !parser->failed) {
        unsigned char current = (unsigned char)*parser->cursor++;
        if (current == '\\') {
            char escaped = *parser->cursor++;
            switch (escaped) {
                case '"': buffer_append_n(&buffer, "\"", 1); break;
                case '\\': buffer_append_n(&buffer, "\\", 1); break;
                case '/': buffer_append_n(&buffer, "/", 1); break;
                case 'b': buffer_append_n(&buffer, "\b", 1); break;
                case 'f': buffer_append_n(&buffer, "\f", 1); break;
                case 'n': buffer_append_n(&buffer, "\n", 1); break;
                case 'r': buffer_append_n(&buffer, "\r", 1); break;
                case 't': buffer_append_n(&buffer, "\t", 1); break;
                case 'u': {
                    int digits[4];
                    uint32_t codepoint = 0;
                    size_t i;
                    for (i = 0; i < 4; ++i) {
                        digits[i] = hex_value(parser->cursor[i]);
                        if (digits[i] < 0) parser->failed = 1;
                        codepoint = (codepoint << 4) | (uint32_t)(digits[i] < 0 ? 0 : digits[i]);
                    }
                    parser->cursor += 4;
                    if (!parser->failed && codepoint >= 0xD800 && codepoint <= 0xDBFF) {
                        uint32_t low = 0;
                        if (parser->cursor[0] != '\\' || parser->cursor[1] != 'u') {
                            parser->failed = 1;
                        } else {
                            parser->cursor += 2;
                            for (i = 0; i < 4; ++i) {
                                digits[i] = hex_value(parser->cursor[i]);
                                if (digits[i] < 0) parser->failed = 1;
                                low = (low << 4) | (uint32_t)(digits[i] < 0 ? 0 : digits[i]);
                            }
                            parser->cursor += 4;
                            if (low < 0xDC00 || low > 0xDFFF) parser->failed = 1;
                            else codepoint = 0x10000 + ((codepoint - 0xD800) << 10) + (low - 0xDC00);
                        }
                    } else if (!parser->failed && codepoint >= 0xDC00 && codepoint <= 0xDFFF) {
                        parser->failed = 1;
                    }
                    if (!parser->failed) {
                        char utf8[4];
                        size_t length = append_utf8(utf8, codepoint);
                        if (!length) parser->failed = 1;
                        else buffer_append_n(&buffer, utf8, length);
                    }
                    break;
                }
                default: parser->failed = 1; break;
            }
        } else if (current < 0x20) {
            parser->failed = 1;
        } else {
            buffer_append_n(&buffer, (const char *)&current, 1);
        }
    }
    if (*parser->cursor != '"') parser->failed = 1;
    else ++parser->cursor;
    if (parser->failed || buffer.failed) {
        free(buffer.data);
        return NULL;
    }
    if (!buffer.data) buffer.data = copy_string("", 0);
    if (!buffer.data || !track_string(buffer.data)) {
        free(buffer.data);
        parser->failed = 1;
        return NULL;
    }
    return buffer.data;
}

static int json_parse_value(JsonParser *parser, UniValue *output);

static int json_parse_array(JsonParser *parser, UniValue *output) {
    UniList *list = (UniList *)uni_list_new();
    if (!list) return parser->failed = 1, 0;
    ++parser->cursor;
    json_skip_space(parser);
    if (*parser->cursor == ']') {
        ++parser->cursor;
    } else {
        for (;;) {
            UniValue item;
            memset(&item, 0, sizeof(item));
            if (!json_parse_value(parser, &item) || !uni_list_push(list, &item)) {
                parser->failed = 1;
                return 0;
            }
            json_skip_space(parser);
            if (*parser->cursor == ']') {
                ++parser->cursor;
                break;
            }
            if (*parser->cursor != ',') return parser->failed = 1, 0;
            ++parser->cursor;
            json_skip_space(parser);
        }
    }
    output->type = UNI_LIST;
    output->pointer = list;
    return 1;
}

static int json_parse_object(JsonParser *parser, UniValue *output) {
    UniMap *map = (UniMap *)uni_map_new();
    if (!map) return parser->failed = 1, 0;
    ++parser->cursor;
    json_skip_space(parser);
    if (*parser->cursor == '}') {
        ++parser->cursor;
    } else {
        for (;;) {
            char *key = json_parse_string(parser);
            UniValue item;
            if (!key) return 0;
            json_skip_space(parser);
            if (*parser->cursor != ':') return parser->failed = 1, 0;
            ++parser->cursor;
            json_skip_space(parser);
            memset(&item, 0, sizeof(item));
            if (!json_parse_value(parser, &item) || !set_entry(map, key, &item)) {
                parser->failed = 1;
                return 0;
            }
            json_skip_space(parser);
            if (*parser->cursor == '}') {
                ++parser->cursor;
                break;
            }
            if (*parser->cursor != ',') return parser->failed = 1, 0;
            ++parser->cursor;
            json_skip_space(parser);
        }
    }
    output->type = UNI_MAP;
    output->pointer = map;
    return 1;
}

static int json_parse_value(JsonParser *parser, UniValue *output) {
    char *end;
    json_skip_space(parser);
    if (++parser->depth > 128) return parser->failed = 1, 0;
    memset(output, 0, sizeof(*output));
    switch (*parser->cursor) {
        case '"':
            output->type = UNI_STRING;
            output->pointer = json_parse_string(parser);
            if (!output->pointer) parser->failed = 1;
            break;
        case '[':
            if (!json_parse_array(parser, output)) parser->failed = 1;
            break;
        case '{':
            if (!json_parse_object(parser, output)) parser->failed = 1;
            break;
        case 't':
            if (strncmp(parser->cursor, "true", 4) != 0) parser->failed = 1;
            else {
                parser->cursor += 4;
                output->type = UNI_BOOL;
                output->integer = 1;
            }
            break;
        case 'f':
            if (strncmp(parser->cursor, "false", 5) != 0) parser->failed = 1;
            else {
                parser->cursor += 5;
                output->type = UNI_BOOL;
            }
            break;
        case 'n':
            if (strncmp(parser->cursor, "null", 4) != 0) parser->failed = 1;
            else parser->cursor += 4;
            break;
        default:
            errno = 0;
            if (*parser->cursor == '-' || isdigit((unsigned char)*parser->cursor)) {
                int floating = 0;
                const char *start = parser->cursor;
                const char *scan = start;
                if (*scan == '-') ++scan;
                if (*scan == '0') {
                    ++scan;
                    if (isdigit((unsigned char)*scan)) parser->failed = 1;
                } else if (*scan >= '1' && *scan <= '9') {
                    do {
                        ++scan;
                    } while (isdigit((unsigned char)*scan));
                } else {
                    parser->failed = 1;
                }
                if (!parser->failed && *scan == '.') {
                    floating = 1;
                    ++scan;
                    if (!isdigit((unsigned char)*scan)) parser->failed = 1;
                    while (isdigit((unsigned char)*scan)) ++scan;
                }
                if (!parser->failed && (*scan == 'e' || *scan == 'E')) {
                    floating = 1;
                    ++scan;
                    if (*scan == '+' || *scan == '-') ++scan;
                    if (!isdigit((unsigned char)*scan)) parser->failed = 1;
                    while (isdigit((unsigned char)*scan)) ++scan;
                }
                if (parser->failed) break;
                if (floating) {
                    double number = strtod(parser->cursor, &end);
                    if (end != scan || errno == ERANGE) {
                        parser->failed = 1;
                    } else {
                        parser->cursor = end;
                        output->type = UNI_FLOAT;
                        output->real = number;
                    }
                } else {
                    long long number = strtoll(parser->cursor, &end, 10);
                    if (end != scan || errno == ERANGE) {
                        parser->failed = 1;
                    } else {
                        parser->cursor = end;
                        output->type = UNI_INT;
                        output->integer = (int64_t)number;
                    }
                }
            } else {
                parser->failed = 1;
            }
    }
    --parser->depth;
    return !parser->failed;
}

int32_t uni_json_decode(const char *text, UniValue *output) {
    JsonParser parser;
    if (!text || !output) return 0;
    memset(output, 0, sizeof(*output));
    parser.cursor = text;
    parser.depth = 0;
    parser.failed = 0;
    if (!json_parse_value(&parser, output)) {
        memset(output, 0, sizeof(*output));
        set_runtime_error("invalid JSON");
        return 0;
    }
    json_skip_space(&parser);
    if (*parser.cursor != '\0') {
        memset(output, 0, sizeof(*output));
        set_runtime_error("trailing data after JSON value");
        return 0;
    }
    return 1;
}

void *uni_result_new(int32_t is_ok, const UniValue *value) {
    UniResult *result;
    if (!value) {
        set_runtime_error("Result value cannot be null");
        return NULL;
    }
    result = (UniResult *)malloc(sizeof(UniResult));
    if (!result) {
        set_runtime_error("out of memory creating Result");
        return NULL;
    }
    result->is_ok = is_ok != 0;
    result->value = *value;
    if (!track_result(result)) {
        free(result);
        set_runtime_error("out of memory tracking Result");
        return NULL;
    }
    ensure_shutdown_handler();
    return result;
}

int32_t uni_result_is_ok(const UniValue *value) {
    UniResult *result;
    if (!value || value->type != 10 || !value->pointer) return 0;
    result = (UniResult *)value->pointer;
    return result->is_ok;
}

int32_t uni_result_unwrap(const UniValue *value, UniValue *output) {
    UniResult *result;
    if (!value || !output || value->type != 10 || !value->pointer) {
        set_runtime_error("unwrap expects a Result value");
        return 0;
    }
    result = (UniResult *)value->pointer;
    if (!result->is_ok) {
        char *message = uni_value_to_string(&result->value);
        set_runtime_error(message ? message : "Result contains an error");
        return 0;
    }
    *output = result->value;
    return 1;
}

static int value_as_number(const UniValue *value, long double *number) {
    if (!value || !number) return 0;
    if (value->type == UNI_BOOL || value->type == UNI_INT) {
        *number = (long double)value->integer;
        return 1;
    }
    if (value->type == UNI_FLOAT) {
        *number = (long double)value->real;
        return 1;
    }
    return 0;
}

static void set_int_value(UniValue *output, int64_t number) {
    memset(output, 0, sizeof(*output));
    output->type = UNI_INT;
    output->integer = number;
}

static void set_bool_value(UniValue *output, int value) {
    memset(output, 0, sizeof(*output));
    output->type = UNI_BOOL;
    output->integer = value != 0;
}

static int string_compare(const UniValue *left, const UniValue *right, int *comparison) {
    if (left->type != UNI_STRING || right->type != UNI_STRING) return 0;
    *comparison = strcmp(
        left->pointer ? (const char *)left->pointer : "",
        right->pointer ? (const char *)right->pointer : ""
    );
    return 1;
}

int32_t uni_value_binary(
    int32_t operation,
    const UniValue *left,
    const UniValue *right,
    UniValue *output
) {
    long double left_number;
    long double right_number;
    int comparison;
    if (!left || !right || !output) {
        set_runtime_error("invalid dynamic operation arguments");
        return 0;
    }
    memset(output, 0, sizeof(*output));

    if (operation >= 5) {
        if (left->type == UNI_NULL || right->type == UNI_NULL) {
            comparison = left->type == right->type ? 0 : (left->type == UNI_NULL ? -1 : 1);
        } else if (string_compare(left, right, &comparison)) {
        } else if (!value_as_number(left, &left_number) ||
                   !value_as_number(right, &right_number)) {
            set_runtime_error("dynamic values cannot be compared");
            return 0;
        } else {
            comparison = left_number < right_number ? -1 : left_number > right_number ? 1 : 0;
        }
        set_bool_value(
            output,
            operation == 5 ? comparison == 0 :
            operation == 6 ? comparison != 0 :
            operation == 7 ? comparison < 0 :
            operation == 8 ? comparison <= 0 :
            operation == 9 ? comparison > 0 : comparison >= 0
        );
        return 1;
    }

    if (operation == 0 && left->type == UNI_STRING && right->type == UNI_STRING) {
        const char *left_text = left->pointer ? (const char *)left->pointer : "";
        const char *right_text = right->pointer ? (const char *)right->pointer : "";
        size_t left_length = strlen(left_text);
        size_t right_length = strlen(right_text);
        char *joined;
        if (right_length > SIZE_MAX - left_length - 1) {
            set_runtime_error("string concatenation overflow");
            return 0;
        }
        joined = (char *)malloc(left_length + right_length + 1);
        if (!joined) {
            set_runtime_error("out of memory concatenating strings");
            return 0;
        }
        memcpy(joined, left_text, left_length);
        memcpy(joined + left_length, right_text, right_length + 1);
        if (!track_string(joined)) {
            free(joined);
            set_runtime_error("out of memory tracking string");
            return 0;
        }
        output->type = UNI_STRING;
        output->pointer = joined;
        return 1;
    }

    if (!value_as_number(left, &left_number) ||
        !value_as_number(right, &right_number)) {
        set_runtime_error("dynamic arithmetic requires numeric values");
        return 0;
    }
    if (left->type == UNI_FLOAT || right->type == UNI_FLOAT) {
        output->type = UNI_FLOAT;
        switch (operation) {
            case 0: output->real = (double)(left_number + right_number); break;
            case 1: output->real = (double)(left_number - right_number); break;
            case 2: output->real = (double)(left_number * right_number); break;
            case 3:
                if (right_number == 0) {
                    set_runtime_error("division by zero");
                    return 0;
                }
                output->real = (double)(left_number / right_number);
                break;
            default:
                set_runtime_error("unsupported dynamic arithmetic operation");
                return 0;
        }
        return 1;
    }

    if (operation == 3 && right->integer == 0) {
        set_runtime_error("division by zero");
        return 0;
    }
    if (operation == 4 && right->integer == 0) {
        set_runtime_error("modulo by zero");
        return 0;
    }
    if (left->type != UNI_INT && left->type != UNI_BOOL) {
        set_runtime_error("dynamic arithmetic requires integer values");
        return 0;
    }
    if (right->type != UNI_INT && right->type != UNI_BOOL) {
        set_runtime_error("dynamic arithmetic requires integer values");
        return 0;
    }
    switch (operation) {
        case 0:
            if ((right->integer > 0 && left->integer > INT64_MAX - right->integer) ||
                (right->integer < 0 && left->integer < INT64_MIN - right->integer)) {
                set_runtime_error("integer addition overflow");
                return 0;
            }
            set_int_value(output, left->integer + right->integer);
            break;
        case 1:
            if ((right->integer < 0 && left->integer > INT64_MAX + right->integer) ||
                (right->integer > 0 && left->integer < INT64_MIN + right->integer)) {
                set_runtime_error("integer subtraction overflow");
                return 0;
            }
            set_int_value(output, left->integer - right->integer);
            break;
        case 2:
            if (left->integer > 0) {
                if ((right->integer > 0 && left->integer > INT64_MAX / right->integer) ||
                    (right->integer < 0 && right->integer < INT64_MIN / left->integer)) {
                    set_runtime_error("integer multiplication overflow");
                    return 0;
                }
            } else if (left->integer < 0) {
                if ((right->integer > 0 && left->integer < INT64_MIN / right->integer) ||
                    (right->integer < 0 && left->integer < INT64_MAX / right->integer)) {
                    set_runtime_error("integer multiplication overflow");
                    return 0;
                }
            }
            set_int_value(output, left->integer * right->integer);
            break;
        case 3:
            if (left->integer == INT64_MIN && right->integer == -1) {
                set_runtime_error("integer division overflow");
                return 0;
            }
            set_int_value(output, left->integer / right->integer);
            break;
        case 4:
            set_int_value(output, left->integer % right->integer);
            break;
        default:
            set_runtime_error("unsupported dynamic arithmetic operation");
            return 0;
    }
    return 1;
}

