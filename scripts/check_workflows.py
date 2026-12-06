"""Optional local YAML consistency check; requires PyYAML (not runtime)."""
from pathlib import Path
import yaml


def main():
    workflows = {}
    for path in Path('.github/workflows').glob('*.yml'):
        value = yaml.load(path.read_text(encoding='utf-8'), Loader=yaml.BaseLoader)
        assert 'on' in value and 'jobs' in value, path
        workflows[path.stem] = value
    assert workflows['collect']['on']['schedule'][0]['cron'] == '30 0 * * *'
    assert 'schedule' not in workflows['weekly']['on']  # legacy weekly is manual only
    assert workflows['trending-rank']['on']['schedule'][0]['cron'] == '37 11 * * 5'
    assert workflows['monthly']['on']['schedule'][0]['cron'] == '0 10 * * 6'
    assert workflows['selection']['on']['issue_comment']['types'] == ['created']
    assert workflows['run']['concurrency']['cancel-in-progress'] == 'false'
    for name in ('collect', 'weekly', 'monthly', 'selection'):
        assert workflows[name]['jobs'][name]['uses'] == './.github/workflows/run.yml'
    print(f'{len(workflows)} workflow YAML files parsed; triggers/shared runner checked (not remote validation)')


if __name__ == '__main__':
    main()
