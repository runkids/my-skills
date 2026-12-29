#!/usr/bin/env python3
"""Print the project documentation a task needs. Python 3.8+, standard library only."""
from collections import Counter
import difflib
import fnmatch
import functools
import io
import json
import os
from pathlib import Path
import posixpath
import re
import stat
import sys
import unicodedata
from urllib.parse import unquote

VERSION = '1.0.2'  # x-release-please-version
RESERVED = ('check', 'list', '--version')


def script_root():
    """The script's parent's parent, or its symlink target's when that is the only way to a config."""
    path = os.path.abspath(__file__)
    root = os.path.dirname(os.path.dirname(path))
    if (os.path.islink(path) and not os.environ.get('AI_CONTEXT_CONFIG')
            and os.path.basename(os.path.dirname(path)).lower() != 'scripts'
            and not os.path.exists(os.path.join(root, 'wiki', 'ai-context.json'))):
        root = os.path.dirname(os.path.dirname(os.path.realpath(path)))
    return root


ROOT = os.path.realpath(os.environ.get('AI_CONTEXT_ROOT') or script_root())
CFG_PATH = os.path.realpath(os.environ.get('AI_CONTEXT_CONFIG') or os.path.join(ROOT, 'wiki', 'ai-context.json'))

USAGE = """usage: ai-context.py list | --find <text> | <topic> [<topic>...] | check
  list          show topics and descriptions (default)
  --find        locate literal text in routed sections
  <topic>       print the selected files or sections
  check         validate paths, headings, byte limits and coverage
  --version     identify this copy
  -h, --help    print this help"""

# Old templates included empty options even on projects that never used them.
LEGACY = {'mounts': {}, 'indexed': [], 'warnings': {}, 'compactPathLinks': False,
          'okfReservedPages': False}
OLD_FLAGS = {'--json', '--preview', '--dedupe', '--strict'}


def migration(fields):
    raise ValueError('Legacy option(s): ' + ', '.join(fields) +
                     '. Keep the 0.x router or see https://github.com/runkids/agents-context-router/blob/main/skills/agents-context-router/references/migration.md')


def unique_keys(pairs):
    """Refuse a repeated key: json would keep its last value and silently drop the others."""
    seen = set()
    for key, _ in pairs:
        if key in seen:
            raise KeyError(key)
        seen.add(key)
    return dict(pairs)


def load_cfg():
    if not os.path.exists(CFG_PATH):
        raise ValueError(f'missing {CFG_PATH}. Check AI_CONTEXT_ROOT and AI_CONTEXT_CONFIG.')
    try:
        cfg = json.loads(Path(CFG_PATH).read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    except OSError as error:
        raise ValueError(f'config {CFG_PATH}: {error.strerror}') from error
    except UnicodeError as error:
        raise ValueError(f'config {CFG_PATH}: invalid UTF-8: {error}') from error
    except json.JSONDecodeError as error:
        raise ValueError(f'config {CFG_PATH}: invalid JSON: {error}') from error
    except KeyError as error:
        raise ValueError(f'config {CFG_PATH}: duplicate key {error}') from error
    if not isinstance(cfg, dict):
        raise ValueError(f'config {CFG_PATH}: expected an object')
    removed = [key for key, default in LEGACY.items()
               if key in cfg and (type(cfg[key]) is not type(default) or cfg[key] != default)]
    if os.environ.get('AI_CONTEXT_LOG'):
        removed.append('AI_CONTEXT_LOG')
    if removed:
        migration(removed)
    if not isinstance(cfg.get('topics'), dict):
        raise ValueError(f'config {CFG_PATH}: topics: expected an object')
    if not isinstance(cfg.get('stripFrontmatter', False), bool):
        raise ValueError('stripFrontmatter: expected a boolean')
    return cfg


def validate_topic_shape(cfg, name):
    """Reject only topic shapes that cannot render."""
    topic, field = cfg['topics'][name], f'config {CFG_PATH}: topics.{name}'
    if not isinstance(topic, dict):
        raise ValueError(f'{field}: expected an object')
    if not isinstance(topic.get('sources'), list) or not topic['sources']:
        raise ValueError(f'{field}.sources: expected a list with at least one source')
    for source in topic['sources']:
        if not isinstance(source, dict):
            raise ValueError(f'{field}.sources: expected source objects')
        if not isinstance(source.get('path'), str) or not source['path']:
            raise ValueError(f'{field}.sources.path: expected a string with a file path')


def validate_check(cfg):
    where = f'config {CFG_PATH}: '
    for field in ('budgets', 'unrouted'):
        if not isinstance(cfg.get(field, {}), dict):
            raise ValueError(f'{where}{field}: expected an object')
    for field in ('rootInstructions', 'wikiDir', 'historyDir', 'routerFile'):
        if not isinstance(cfg.get(field, ''), str):
            raise ValueError(f'{where}{field}: expected a string')
    budgets = cfg.get('budgets', {})
    caps = [('budgets.' + field, budgets.get(field, 0))
            for field in ('rootInstructionsMaxBytes', 'defaultTopicMaxBytes')]
    for name, topic in cfg['topics'].items():
        if name in RESERVED:
            raise ValueError(f'{where}topic {name!r} is a reserved command; rename the topic')
        if not name or name != name.strip():
            raise ValueError(f'{where}topic {name!r}: use a nonempty name without leading or trailing whitespace')
        validate_topic_shape(cfg, name)
        caps.append((f'topics.{name}.maxBytes', topic.get('maxBytes', 0)))
    for field, value in caps:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f'{where}{field}: expected a number')


def diagnostic(value):
    """Keep a diagnostic on one line without changing ordinary Unicode."""
    text = str(value).replace('\u2028', r'\u2028').replace('\u2029', r'\u2029')
    return ''.join(f'\\x{ord(c):02x}' if unicodedata.category(c) == 'Cc' else c
                   for c in text).encode('utf-8', 'backslashreplace').decode('utf-8')


def resolve(name):
    """Check the physical boundary, even with an external configuration."""
    path = Path(ROOT, name.replace('\\', '/')).resolve()
    root = Path(os.path.realpath(ROOT))
    prefix = Path(*path.parts[:len(root.parts)])
    # A case-insensitive volume may preserve the spelling of an absolute alias.
    if prefix != root and not (prefix.exists() and prefix.samefile(root)):
        raise ValueError(f'{name}: outside repo')
    return root / path.relative_to(prefix)


def read_text(name, *, newline=None):
    path = resolve(name)
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError(f'{name}: expected a regular file')
    try:
        with path.open(encoding='utf-8', newline=newline) as stream:
            return stream.read()
    except UnicodeDecodeError as error:
        raise ValueError(f'{name}: invalid UTF-8: {error}') from error


def frontmatter_end(lines):
    """Return the end of a closed leading frontmatter envelope, without parsing YAML."""
    if not lines or lines[0].lstrip('\ufeff').rstrip(' \t\r') != '---':
        return 0
    for i in range(1, len(lines)):
        if lines[i].rstrip(' \t\r') in ('---', '...'):
            return i + 1
    # A leading thematic break without a closing delimiter is ordinary Markdown.
    return 0


def page_description(lines):
    """Read a supported single-line YAML string from a closed envelope."""
    end = frontmatter_end(lines)
    for index in range(1, end - 1):
        match = re.match(r'^description:[ \t]+(.*)$', lines[index])
        if not match:
            continue
        for following in lines[index + 1:end - 1]:
            if not following.strip() or following.lstrip().startswith('#'):
                continue
            if following.startswith((' ', '\t')):
                return ''
            break
        value = match.group(1).strip(' \t\r')
        if value.startswith(('"', "'")):
            if value[0] == '"':
                try:
                    result, end_value = json.JSONDecoder().raw_decode(value)
                except ValueError:
                    return ''
            else:
                quoted = re.match(r"'((?:[^']|'')*)'", value)
                if not quoted:
                    return ''
                result, end_value = quoted.group(1).replace("''", "'"), quoted.end()
            if not re.fullmatch(r'(?:[ \t]+(?:#.*)?)?', value[end_value:]):
                return ''
        else:
            result = re.split(r'[ \t]+#', value, maxsplit=1)[0].strip(' \t')
            if (not result or result[0] in '[]{},#&*!|>%@`'
                    or re.match(r'^[-?:](?:[ \t]|$)', result)
                    or re.search(r':(?:[ \t]|$)', result)
                    or result.lower() in ('~', 'null')):
                return ''
        if any(unicodedata.category(c) in ('Cc', 'Cs', 'Zl', 'Zp') and c != '\t' for c in result):
            return ''
        return result
    return ''


def topic_description(topic):
    try:
        if 'description' in topic:
            return diagnostic(topic['description'])
        return page_description(read_text(topic['sources'][0]['path']).split('\n'))
    except (OSError, ValueError, RuntimeError, TypeError, LookupError, AttributeError):
        return ''


HEAD = re.compile(r'^ {0,3}(#{1,6})([ \t].*)?$')
FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})')
BLOCK_HTML = re.compile(r'^ {0,3}</?(?:address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup|dd|details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|footer|form|frame|frameset|h[1-6]|head|header|hr|html|iframe|legend|li|link|main|menu|menuitem|nav|noframes|ol|optgroup|option|p|param|search|section|summary|table|tbody|td|tfoot|th|thead|title|tr|track|ul)(?:\s|/?>|$)', re.I)
LIST_MARKER = re.compile(r'^ {0,3}(?:[-+*]|[0-9]{1,9}[.)])(?:[ \t]+|$)')
THEMATIC_BREAK = re.compile(r' {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*')
HTML_ATTRIBUTE = r"[A-Za-z_:][A-Za-z0-9_.:-]*(?:[ \t\r\n]*=[ \t\r\n]*(?:[^ \t\r\n\"'=<>`]+|'[^']*'|\"[^\"]*\"))?"
HTML_TAG = re.compile(r'</[A-Za-z][A-Za-z0-9-]*[ \t\r\n]*>|<[A-Za-z][A-Za-z0-9-]*(?:[ \t\r\n]+' + HTML_ATTRIBUTE + r')*[ \t\r\n]*/?>')


def list_item_indent(item):
    prefix = item[0].rstrip(' \t')
    padding = len(item[0].expandtabs(4)) - len(prefix)
    return len(prefix) + (padding if 1 <= padding <= 4 else 1)


def opening_fence(line):
    mark = FENCE.match(line)
    if mark and (mark[1][0] == '~' or '`' not in line[mark.end():]):
        return mark[1]


def closes_fence(line, fence):
    mark = FENCE.match(line)
    return mark and mark[1].startswith(fence) and not line[mark.end():].strip(' \t')


def headings(lines, frontmatter=False):
    return iter(page_headings('\n'.join(lines), frontmatter))


@functools.lru_cache(maxsize=16)
def page_headings(text, frontmatter):
    """Cache offsets when several topics select different parts of one page."""
    lines = text.split('\n')
    start = frontmatter_end(lines) if frontmatter else 0
    return tuple(scan_headings(lines, start))


def scan_headings(lines, start):
    """Only top-level ATX headings can start or end a routed section."""
    fence = html_end = None
    list_indent = 0
    paragraph = False
    for i in range(start, len(lines)):
        line = lines[i]
        if i == 0 and line.startswith('\ufeff'):
            line = line[1:]
        if fence:
            if closes_fence(line, fence):
                fence = None
            continue
        if html_end is not None:
            if (html_end and re.search(html_end, line, re.I)) or (not html_end and not line.strip()):
                html_end = None
            continue
        if not line.strip():
            paragraph = False
            continue
        # A list's indented blocks, including open fences, end on dedent.
        indent = len(line) - len(line.lstrip(' '))
        if list_indent and (indent >= list_indent or line.startswith('\t')):
            continue
        # A wrapped paragraph can continue a list item without indentation.
        continuation = list_indent if paragraph else 0
        list_indent = 0
        item = LIST_MARKER.match(line)
        if item and not THEMATIC_BREAK.fullmatch(line):
            list_indent = list_item_indent(item)
            paragraph = bool(line[item.end():].strip())
            continue
        fence = opening_fence(line)
        if fence:
            paragraph = False
            continue
        if line.lstrip(' ').startswith('<') and indent <= 3:
            tag = re.match(r'^ {0,3}<(pre|script|style|textarea)(?:\s|>|$)', line, re.I)
            if tag:
                html_end = r'</' + tag[1] + r'\s*>'
            elif re.match(r'^ {0,3}(?:<!--|<\?|<![A-Z]|<!\[CDATA\[)', line):
                html_end = (r'-->' if line.lstrip().startswith('<!--') else r'\?>' if line.lstrip().startswith('<?')
                            else r'\]\]>' if line.lstrip().startswith('<![CDATA[') else '>')
            elif BLOCK_HTML.match(line) or (not paragraph and HTML_TAG.fullmatch(line.strip())):
                html_end = ''
            if html_end is not None:
                if html_end and re.search(html_end, line, re.I):
                    html_end = None
                paragraph = False
                continue
        heading = HEAD.match(line)
        paragraph = not heading
        if paragraph and not line.lstrip().startswith('>'):
            list_indent = continuation
        if heading:
            title = re.sub(r'[ \t]#+$', '', (heading[2] or '').rstrip()).strip()
            yield i, len(heading[1]), title


def spelling_hint(value, choices):
    choices = list(choices)
    folded = value.casefold()
    matches = [name for name in choices if name.casefold() == folded]
    if len(matches) != 1:
        matches = difflib.get_close_matches(value, choices, 1)
    return f' (did you mean {matches[0]!r}?)' if matches else ''


def select_section(src, strip_default=False):
    """Return original line offset, selected lines and active headings."""
    frontmatter = src.get('frontmatter', False)
    if not isinstance(frontmatter, bool):
        raise ValueError(f'{src["path"]}: frontmatter: expected a boolean')
    strip = src.get('stripFrontmatter', strip_default)
    if not isinstance(strip, bool):
        where = f'{src["path"]}: ' if 'stripFrontmatter' in src else ''
        raise ValueError(f'{where}stripFrontmatter: expected a boolean')
    frontmatter = frontmatter or strip
    lines = read_text(src['path']).split('\n')
    if 'heading' not in src:
        start = frontmatter_end(lines) if strip else 0
        return start, lines[start:], None
    hs = list(headings(lines, frontmatter=frontmatter))
    hits = [(i, lv) for i, lv, t in hs if t == src['heading']]
    if len(hits) != 1:  # fail closed: a renamed or duplicated heading must not load the wrong text
        message = f'{src["path"]}: heading {src["heading"]!r} found {len(hits)}x'
        if hits:
            message += ' (lines ' + ', '.join(str(i + 1) for i, _ in hits) + ')'
        elif isinstance(src['heading'], str):
            counts = Counter(title for _, _, title in hs)
            message += spelling_hint(src['heading'], (title for title in counts if counts[title] == 1))
        raise ValueError(message)
    start, level = hits[0]
    end = next((i for i, lv, _ in hs if i > start and lv <= level), len(lines))
    return start, lines[start:end], hs


def trimmed(lines):
    """Join lines as stripped text, but keep a first line's code indentation (four columns or a tab)."""
    first = next((i for i, line in enumerate(lines) if line.strip()), len(lines))
    text = '\n'.join(lines[first:]).rstrip()
    return text if re.match(r' {0,3}\t| {4}', text) else text.lstrip()


def topic_sections(cfg, name):
    """Load and search must agree on whether the selected topic has content."""
    sources = cfg['topics'][name]['sources']
    has_content = False
    for src in sources:
        start, lines, found = select_section(src, cfg.get('stripFrontmatter', False))
        # Neither the source marker nor a selected heading alone supplies a body.
        body = lines[1:] if 'heading' in src else lines
        has_content = has_content or any(line.lstrip('\ufeff').strip() for line in body)
        yield src, start, lines, found
    if not has_content:
        paths = ', '.join(src['path'] for src in sources)
        raise ValueError(f'empty topic {name!r}: check the selected content in {paths}')


def render_parts(cfg, name):
    parts = []
    for src, _, lines, _ in topic_sections(cfg, name):
        label = src['path'] + (f' § {src["heading"]}' if 'heading' in src else '')
        parts.append(f'<!-- {label} -->\n{trimmed(lines)}')
    return parts


def first_match(query, cfg, topic_name):
    """Keep the first match but validate every source before returning it."""
    match = None
    for src, start, lines, found in topic_sections(cfg, topic_name):
        if match is not None:
            continue
        index = next((i for i, line in enumerate(lines) if query in line), None)
        if index is None:
            continue
        name = src['path'].replace('\\', '/')
        if '..' in name.split('/') or os.path.isabs(name):
            name = resolve(name).relative_to(ROOT).as_posix()
        if found is None:
            found = [(start + i, level, text) for i, level, text in
                     headings(lines, frontmatter=start == 0 and src.get('frontmatter', False))]
        title = ''
        for i, _, text in found:
            if i > start + index:
                break
            if i >= start:
                title = '  ' + text
        match = f'{name}:{start + index + 1}{title}'
    return match


def relative_pattern(pattern):
    pattern = pattern.replace('\\', '/')
    while pattern.startswith('./'):
        pattern = pattern[2:]
    return pattern


def history_index(text, directory):
    """Separate local Markdown destinations from literal paths in the index."""
    links = set()

    def destination(match):
        target = match[1] or match[2]
        path = re.split(r'[?#]', target, maxsplit=1)[0]
        if path and not re.match(r'^(?:/|[a-zA-Z][\w+.-]*:)', path):
            links.add(posixpath.normpath(posixpath.join(directory, unquote(path))))
        return ' '

    plain = re.sub(r'(?m)(?:\[[^\]\n]*\]\(|^ {0,3}\[[^\]\n]+\]:)[ \t]*'
                   r'(?:<([^>\n]+)>|((?:[^\s()]|\([^()\n]*\))+))', destination, text)
    # A reference link's label can name a different file from its destination.
    return links, re.sub(r'\[[^\]\n]*\]\[[^\]\n]*\]', ' ', plain)


def mentions_path(text, path):
    def boundary(char, punctuation):
        return (char.isspace() or char in punctuation or
                (not char.isascii() and unicodedata.category(char).startswith('P')))

    start = text.find(path)
    while start >= 0:
        left = start - 2 if text.endswith('./', 0, start) else start
        end = start + len(path)
        before = text[left - 1] if left else ' '
        after = text[end:end + 1] or ' '
        if after == '.' and (end + 1 == len(text) or text[end + 1].isspace()):
            after = ' '
        if boundary(before, "'\"`[({<|*") and boundary(after, "'\"`])}>|*,:;!?"):
            return True
        start = text.find(path, start + 1)
    return False


def orphans(cfg):
    """Find wiki pages, historical records and nested instructions with no route."""
    @functools.lru_cache(maxsize=None)
    def entries(directory):
        return set(os.listdir(directory))

    def disk_path(name):
        # resolve() may retain the caller's case while os.walk reports the disk spelling.
        path = resolve(name)
        parent = Path(ROOT)
        for part in path.relative_to(ROOT).parts:
            child = parent / part
            names = entries(parent)
            if part not in names:
                if not child.exists():
                    return path
                child = next((parent / n for n in names if n.casefold() == part.casefold()
                              and child.samefile(parent / n)), child)
            parent = child
        return parent

    wiki = disk_path(cfg.get('wikiDir', 'wiki'))
    history = disk_path(cfg.get('historyDir', str(wiki / 'history')))
    router = cfg.get('routerFile', str(wiki / 'README.md'))
    index_path = disk_path(router)
    links, plain = history_index(read_text(router), index_path.parent.relative_to(ROOT).as_posix())
    exempt = {index_path, disk_path(cfg.get('rootInstructions', 'AGENTS.md'))}
    routed = set()
    for topic in cfg['topics'].values():
        for src in topic['sources']:
            try:
                routed.add(disk_path(src['path']))
            except (OSError, ValueError, RuntimeError):
                continue  # Rendering reports the invalid source.
    allowed = [relative_pattern(key) for key in cfg.get('unrouted', {})]
    skip = cfg.get('skipDirs', [])
    if not isinstance(skip, list) or not all(isinstance(p, str) for p in skip):
        raise ValueError('skipDirs: expected a list of strings')
    patterns = [relative_pattern(p).rstrip('/') for p in skip]
    ignored = {'node_modules', 'dist', 'build', 'vendor', 'target'}

    def matches(path, patterns):
        name = path.relative_to(ROOT).as_posix()
        return any(name == pat or fnmatch.fnmatchcase(name, pat) for pat in patterns)

    def skipped(path):
        if wiki == path or wiki in path.parents:
            return False
        while path != Path(ROOT):
            if path.name.startswith('.') or path.name in ignored or matches(path, patterns):
                return True
            path = path.parent
        return False

    def report(error):
        raise error

    for directory, dirs, files in os.walk(ROOT, onerror=report):
        base = Path(directory)
        dirs[:] = [d for d in dirs if d != '.git' and
                   (base / d in wiki.parents or not skipped(base / d))]
        if skipped(base):
            continue
        for name in files:
            if not name.lower().endswith('.md'):
                continue
            path = base / name
            if path in exempt or matches(path, allowed):
                continue
            rel = path.relative_to(ROOT).as_posix()
            if history in path.parents:
                short = os.path.relpath(path, wiki).replace(os.sep, '/')
                if rel not in links and not mentions_path(plain, short) and not mentions_path(plain, rel):
                    yield f'{rel}: history file not indexed in {router}'
            elif wiki in path.parents or name.lower() == 'agents.md':
                if resolve(rel) not in routed:
                    kind = 'wiki page' if wiki in path.parents else 'scoped instructions'
                    yield f'{rel}: {kind} no topic loads'


# Equal-length backtick runs can span lines within a paragraph.
CODE_OR_COMMENT = re.compile(r'\\[\\`<]|(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)|<!--', re.S)


def visible_fragments(text, comment):
    """Yield text outside comments and return whether a comment remains open."""
    while text:
        if comment:
            _, end, text = text.partition('-->')
            comment = not end
            continue
        opener = next((m for m in CODE_OR_COMMENT.finditer(text) if m[0] == '<!--'), None)
        if not opener:
            yield text
            break
        yield text[:opener.start()]
        text = text[opener.end():]
        comment = True
    return comment


def kernel_listings(rules):
    """Keep visible fragments separate so comments cannot splice a topic name."""
    fence = None
    indents = [0]
    comment = False
    paragraph = []
    # Preserve CR/LF inside topic names and treat Unicode separators as text.
    for line in io.StringIO(rules.lstrip('\ufeff'), newline=''):
        content = line.rstrip('\r\n').expandtabs(4)
        leading = len(content) - len(content.lstrip(' '))
        blank = leading == len(content)
        if fence and (blank or leading >= indents[-1]):
            if closes_fence(content[indents[-1]:], fence):
                fence = None
            continue
        fence = None
        depth = len(indents) - 1
        while leading < indents[depth]:
            depth -= 1
        content = content[indents[depth]:]
        if paragraph and (blank or LIST_MARKER.match(content) or opening_fence(content)
                          or THEMATIC_BREAK.fullmatch(content) or HEAD.match(content)
                          or content.lstrip(' ').startswith(('>', '<!--'))):
            comment = yield from visible_fragments(''.join(paragraph), False)
            paragraph.clear()
        if comment:
            comment = yield from visible_fragments(line, True)
            continue
        if blank:
            continue
        # Wrapped prose can continue a list item without indentation.
        if not paragraph:
            del indents[depth + 1:]
            while (item := LIST_MARKER.match(content)) and not THEMATIC_BREAK.fullmatch(content):
                width = list_item_indent(item)
                indents.append(indents[-1] + width)
                content = content[width:]
            fence = opening_fence(content)
            if fence:
                continue
            if HEAD.match(content):
                comment = yield from visible_fragments(line, False)
                continue
        paragraph.append(line)
    yield from visible_fragments(''.join(paragraph), comment)


def budget_advice(sources, parts, excess):
    seen = {}
    for i, source in enumerate(sources):
        first = seen.setdefault(json.dumps(source, sort_keys=True), i)
        # Removing one repeated block also removes its two separating newlines.
        if first != i and len(parts[i].encode('utf-8')) + 2 >= excess:
            return f'Duplicate source: {source["path"]} (sources[{first}], sources[{i}])'
    return 'split the content'


def check(cfg):
    validate_check(cfg)
    errors = []
    budgets = cfg.get('budgets', {})

    def measure(name, parts, cap, sources=()):
        size = len('\n\n'.join(parts).encode('utf-8'))
        print(f'{diagnostic(name):18} {size:6} B  (cap {cap})')
        if size > cap:
            advice = budget_advice(sources, parts, size - cap)
            errors.append(f'{name} {size} B > {cap} ({advice})')

    kernel = cfg.get('rootInstructions', 'AGENTS.md')
    rules = read_text(kernel, newline='')  # Count the original line endings in the file budget.
    measure(kernel, [rules], budgets.get('rootInstructionsMaxBytes', 8192))
    listings = tuple(kernel_listings(rules))
    for name, topic in cfg['topics'].items():
        spelling = f'`{name}`'
        if not any(spelling in part for part in listings):
            errors.append(f'{name}: not listed in {kernel}. Add {spelling} in backticks '
                          'outside HTML comments and fenced code.')
        try:
            parts = render_parts(cfg, name)
        except (ValueError, OSError, RuntimeError) as error:
            errors.append(f'{name}: {error}')
            continue
        cap = topic.get('maxBytes', budgets.get('defaultTopicMaxBytes', 16384))
        measure(name, parts, cap, topic['sources'])
    errors.extend(orphans(cfg))
    for error in errors:
        print('FAIL', diagnostic(error))
    print(f'{len(errors)} problem(s)' if errors else 'ok')
    return int(bool(errors))


def run(args):
    if args == ['--version']:
        print(f'agents-context-router {VERSION}')
        return 0
    help_requested = args in (['--help'], ['-h'])
    try:
        cfg = load_cfg()
    except (ValueError, OSError):
        if not help_requested:
            raise
        print(USAGE)
        return 0
    topics = cfg['topics']
    if help_requested and args[0] not in topics:
        print(USAGE)
        return 0
    if args == ['list']:
        for name, topic in topics.items():
            print(f'{diagnostic(name):18} {topic_description(topic)}')
        return 0
    if args == ['check']:
        return check(cfg)
    # Buffer results so a bad final source never produces a partial task context.
    results = []
    if args[0] == '--find' and '--find' not in topics:
        if len(args) != 2 or not args[1]:
            raise ValueError('--find requires one nonempty query')
        for name in topics:
            validate_topic_shape(cfg, name)
            match = first_match(args[1], cfg, name)
            if match is not None:
                results.append(f'{diagnostic(name)}  {diagnostic(match)}')
        if results:
            print('\n'.join(results))
    else:
        removed = [a for a in args if a in OLD_FLAGS and (a not in topics or args[0] in ('list', 'check'))]
        if removed:
            migration(removed)
        for name in args:
            if name not in topics:
                hint = spelling_hint(name, (key for key in topics if key not in RESERVED))
                print(f'unknown topic {name!r}; rerun this script with list{hint}', file=sys.stderr)
                return 1
            validate_topic_shape(cfg, name)
            results.extend(render_parts(cfg, name))
        print('\n\n'.join(results))
    return 0


def main(argv):
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    args = argv[1:] or ['list']
    try:
        return run(args)
    except BrokenPipeError:
        raise
    except (OSError, ValueError, RuntimeError) as error:
        print('FAIL', diagnostic(error), file=sys.stdout if args == ['check'] else sys.stderr)
        return 1


if __name__ == '__main__':
    try:
        status = main(sys.argv)
        sys.stdout.flush()
    except BrokenPipeError:
        # The reader closed the pipe early, as `| head` does. Leave quietly with the status a shell
        # gives SIGPIPE, and point stdout elsewhere so that exiting does not flush into the pipe again.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        status = 141
    sys.exit(status)
