#!/usr/bin/env python3
"""Stage localized Minecraft resources without editing the source catalogs."""

import argparse
import json
from pathlib import Path
import re
import shutil


ROOT = Path(__file__).resolve().parents[1]
NAMESPACES = {
    'buildcraft': ('lang', 'guide/text'),
    'irontanks': ('lang', 'guide/text'),
    'additionalpipes': ('lang',),
}
LOCALE = re.compile(r'[a-z]{2,3}_[a-z]{2,3}\Z')


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def stage(output, namespaces):
    output = output.resolve()
    aliases = load_json(ROOT / 'locale_aliases.json')
    files = {}
    for namespace in namespaces:
        source = ROOT / namespace
        prefix = output / 'assets' / namespace
        for folder in NAMESPACES[namespace]:
            catalogs = {
                path.stem: path for path in (source / folder).glob('*.json')
                if path.stem != 'en_us' and LOCALE.fullmatch(path.stem)
            }
            if not catalogs:
                raise ValueError(f'No catalogs in {source / folder}')
            for locale, path in sorted(catalogs.items()):
                files[prefix / folder / path.name] = path
            for alias, locale in aliases.items():
                if not LOCALE.fullmatch(alias) or alias == 'en_us' or alias in catalogs:
                    raise ValueError(f'Invalid locale alias: {alias}')
                if locale not in catalogs:
                    raise ValueError(f'Unknown alias target {locale} in {source / folder}')
                target = prefix / folder / f'{alias}.json'
                if folder == 'guide/text':
                    pack = load_json(catalogs[locale])
                    pack['language'] = alias
                    files[target] = json.dumps(pack, ensure_ascii=False, indent=2) + '\n'
                else:
                    files[target] = catalogs[locale]
        if namespace == 'irontanks':
            files[prefix / 'guide/languages.json'] = source / 'guide/languages.json'

    for target, contents in files.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(contents, Path):
            shutil.copyfile(contents, target)
        else:
            target.write_text(contents, encoding='utf-8')
    return len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='Minecraft resource root that will contain assets/')
    parser.add_argument('--namespace', choices=NAMESPACES, action='append', help='Stage only the requested namespace(s)')
    args = parser.parse_args()
    try:
        count = stage(args.output, args.namespace or list(NAMESPACES))
    except (OSError, ValueError) as exc:
        parser.exit(1, f'{exc}\n')
    print(f'Staged {count} localization resources in {args.output}')


if __name__ == '__main__':
    main()
