"""Question-led study discovery; importing this module does no scientific work."""
import argparse


STUDIES = {
    'economics': (
        'Active write-up', 'Does a REBCO solenoid beat supercapacitors on lifecycle cost?',
        'studies/economics/RESULTS.md',
        'smes study list',
        'smes study run crossover --output-dir /absolute/new/crossover',
        'Named studies execute optimizers. Select assumptions explicitly; a rerun is a new result edition.'),
    'wide-band': (
        'Recorded NbTi study; deliberate rerun', 'Which unknown inputs can reverse the cost comparison?',
        'studies/economics/WIDE-BAND.md',
        'python -m smes.integrated.economics.wide_band 600 --summarize-only studies/economics/evidence/wide_band.jsonl',
        'python -m smes.integrated.economics.wide_band 600 --run-dir /absolute/new/sweep',
        'Summary reads recorded rows without optimization. Check reports: python -m smes.integrated.economics.wide_band_check --rows /selected/wide_band.jsonl --summarize-only /selected/wide_band_check.jsonl. New check computations replace --summarize-only with --run-dir /absolute/new/check.'),
    'measured': (
        'Recorded comparison; deliberate rerun', 'How do measured node traces change facility storage demand?',
        'studies/economics/MEASURED-TRACES.md',
        'smes study run measured --trace-files /external/trace.csv --output-dir /absolute/new/measured',
        'smes study run measured_nbti --trace-files /external/trace.csv --measured-results /selected/measured.json --output-dir /absolute/new/nbti',
        'Both commands run optimizers. Raw licensed CSVs stay external; NbTi requires a deliberately selected base comparison edition.'),
    'engineering': (
        'Case tools', 'What geometry, loads and protection follow from a selected design?',
        'studies/engineering/README.md',
        'smes engineering create --run-dir /absolute/new/case',
        'smes engineering run --help',
        'A case owns generated results. CAD requires its explicit capability environment; calculations do not qualify a physical device.'),
    'levers': (
        'Recorded design studies', 'Which design changes could improve the modeled system?',
        'studies/levers/README.md',
        'smes lever --help',
        'smes lever L04_highfield highfield --inputs /selected/lever-edition --run-dir /absolute/new/highfield',
        'Eleven distinct question families retain their recorded evidence. Experiments may optimize and require explicitly staged prior outputs.'),
    'exploration': (
        'Recorded exploration', 'Which alternative designs and limiting assumptions are worth testing?',
        'studies/exploration/README.md',
        'smes exploration --help',
        'smes exploration best --inputs /selected/exploration-edition --run-dir /absolute/new/best',
        'Thirty-eight distinct algorithms remain available for deliberate reproduction; they are not all active project priorities.'),
    'native': (
        'Native campaigns and recorded checks', 'Do field, stress and quench models survive independent checks?',
        'data/README.md',
        'smes campaign --help',
        'smes campaign B3 analyze --run-dir /selected/retained/campaign --output-dir /absolute/new/analysis',
        'Analysis reads selected evidence. Native solves are separate expensive actions; B2/B7 and quench use their documented campaign entrypoints.'),
    'presentation': (
        'Closed historical editions', 'Which exact findings were admitted to Atom or recorded in a talk?',
        'releases/README.md',
        'smes release --verify-source',
        'talks/spinor/README.md',
        'Verification checks admitted bytes. It does not update public scientific claims or rebuild a teaching site.'),
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('question', nargs='?', choices=STUDIES)
    args = parser.parse_args(argv)
    if args.question is None:
        for name, (status, question, *_rest) in STUDIES.items():
            print(f'{name}: {question}\n  {status}')
        print('\nUse smes discover QUESTION for evidence, prerequisites and example commands.')
        return
    status, question, evidence, *details = STUDIES[args.question]
    print(f'{question}\nStatus: {status}\nRead: {evidence}')
    print('\n'.join(details))
    print('Commands assume the selected resource checkout; replace absolute example paths before execution.')


if __name__ == '__main__':
    main()
