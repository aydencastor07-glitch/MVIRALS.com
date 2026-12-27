"""Voice edit for episode 1: word times come from ElevenLabs; segments place them on the film clock."""
MILO = "I .08 .16|ordered .28 .40|a .48 .56|pizza .72 .88|at .96 1.04|midnight, 1.12 1.56|but 1.68 1.76|the 1.80 1.84|delivery 1.92 2.32|guy 2.40 2.56|was 2.68 2.80|already 2.88 3.20|INSIDE 3.32 3.52|my 3.60 3.76|house! 4.00 4.28|He 5.573 5.60|was 5.68 5.76|just 5.84 6.08|sitting 6.12 6.32|on 6.40 6.48|my 6.56 6.64|couch, 6.72 7.24|holding 7.36 7.60|the 7.68 7.76|box. 8.00 8.28|I 9.44 9.48|ran 9.52 9.68|to 9.72 9.76|the 9.80 9.84|front 9.92 10.08|door. 10.16 10.853|Locked! 11.067 11.36|I 11.44 11.493|ran 11.547 11.60|to 11.64 11.68|the 11.76 11.84|back 11.96 12.08|door, 12.28 12.507|and 12.533 12.56|he 12.60 12.64|was 12.72 12.80|already 12.88 13.12|THERE! 13.253 13.56|So 14.56 14.64|I 14.80 14.853|hid 14.907 14.96|in 15.00 15.04|the 15.08 15.12|closet. 15.20 16.12|Then 16.16 16.24|my 16.32 16.48|phone 16.60 16.72|buzzed. 16.84 17.52|“Your 17.573 17.68|driver 17.88 18.08|is 18.16 18.24|nearby.” 18.36 19.36|AAAH! 19.52 20.32|I 20.457 20.48|fell 20.56 20.64|out 20.68 20.72|of 20.76 20.80|the 20.88 20.96|closet 21.08 21.28|and 21.36 21.44|landed 21.52 21.84|right 21.92 22.00|at 22.08 22.16|his 22.24 22.32|feet! 22.40 23.12|“Please! 23.202 23.882|What 23.922 24.002|do 24.042 24.082|you 24.162 24.242|WANT?!” 24.322 24.682|So 26.082 26.242|I 26.402 26.442|gave 26.482 26.642|him 26.762 26.882|four. 27.042 27.242|And 28.082 28.242|then 28.402 28.562|every 28.642 28.882|light 28.962 29.122|in 29.162 29.202|the 29.282 29.362|house 29.482 29.602|went 29.682 29.762|out. 29.842 30.22"
GUY = "“You’re .24 .40|late.” .48 1.00|“Extra 2.40 2.80|cheese... 2.96 3.68|right?” 3.84 4.20|“VERY 5.20 5.60|nearby.” 5.68 6.68|“Five 8.80 9.28|stars.” 9.52 10.40"
# id, voice, in, out, silence after
EDIT = [('hook', 'M', 0.0, 4.36, .10), ('couch', 'M', 5.50, 8.34, .15), ('late', 'G', .18, 1.10, .30), ('doors', 'M', 9.38, 13.62, .15), ('cheese', 'G', 2.34, 4.26, .30),
        ('closet', 'M', 14.48, 19.42, .25), ('very', 'G', 5.10, 8.04, .05), ('fall', 'M', 19.44, 23.17, .10), ('please', 'M', 23.18, 24.80, .35), ('stars', 'G', 8.70, 10.48, .40),
        ('four', 'M', 25.55, 27.32, .30), ('dark', 'M', 28.02, 30.24, 2.2)]


def parse(s):
    return [(w.rsplit(' ', 2)[0], float(w.rsplit(' ', 2)[1]), float(w.rsplit(' ', 2)[2])) for w in s.split('|')]


def layout():
    W = {'M': parse(MILO), 'G': parse(GUY)}
    t, T, words = 0.0, {}, []
    for i, v, a, b, gap in EDIT:
        T[i] = (t, t + b - a)
        words += [(w, x - a + t, y - a + t, v, i) for w, x, y in W[v] if a <= x < b]
        t += b - a + gap
    return T, words, t


if __name__ == '__main__':
    T, w, d = layout()
    for k, v in T.items(): print(k, [round(x, 2) for x in v])
    print('total', round(d, 2))
