"""Fixed documents for script-free measurements. Labels encode the workload, not a sample number."""

# Largest power of two per row that fits in a 952-wide tile with 28 px cells.
SIDE = 32
CASES = {
    'empty': (0, 0), 'plain': (1, 0),
    'one': (1, 0), 'row': (SIDE, 0), 'grid': (SIDE ** 2, 0),
    'rules32': (SIDE ** 2, SIDE), 'rules1024': (SIDE ** 2, SIDE ** 2)
}


def document(case):
    if case == 'noscript':
        return '<!doctype html><meta charset=utf-8><body></body>'
    # The deployed InstallPage requires a main world. No application or DOM logic.
    base = '<!doctype html><meta charset=utf-8><script>0</script>'
    if case == 'empty':
        return base + '<body></body>'
    if case == 'plain':
        return base + '<body>First light</body>'
    nodes, rules = CASES[case]
    style = ('body{margin:0;width:896px}div{display:inline-block;vertical-align:top;'
             'width:28px;height:28px;text-align:center;line-height:28px;'
             'color:#173449;background:#b7d3c7}')
    # Match one element per extra selector and hold final appearance constant.
    style += ''.join(f'#n{i}{{color:#173449}}' for i in range(rules))
    cells = ''.join(f'<div id=n{i}>A</div>' for i in range(nodes))
    return base + '<style>' + style + '</style><body>' + cells + '</body>'


# The exact same bytes are used in each view of both renderers.
STYLE = """body{margin:0;background:#dde1df}
article{box-sizing:border-box;position:absolute;top:0;left:0;width:624px;height:524px;
background:#fbfcfa;color:#1d302d;font:18px sans-serif;padding:32px 36px}
h1{margin:0 0 15px;font-size:28px}p{border-top:1px solid #d9deda;
line-height:46px;margin:0}b{font-size:12px;float:right;letter-spacing:2px;
color:#51716e}i{font-style:normal;color:#68968c;padding-right:20px}"""
CONTENT = '<b>STUDIO &nbsp; / &nbsp; 08</b><h1>Field notes</h1>' + ''.join(
    f'<p><i>{i:02}</i>{label}</p>' for i, label in enumerate([
        'Confirm the venue', 'Prepare the first draft', 'Review the specimen sheets',
        'Check the color proof', 'Send the invitation', 'Collect prints',
        'Install the exhibition', 'Open the studio'], 1))
BASE = '<!doctype html><meta charset=utf-8><style>' + STYLE + '</style><body>'
