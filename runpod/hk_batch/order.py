import re, os
s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'subjects.py')).read()
print(' '.join(re.findall(r"'(\w+)'", re.search(r'ORDER = \[(.*?)\]', s, re.S).group(1))))
