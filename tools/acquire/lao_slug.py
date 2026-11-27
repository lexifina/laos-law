"""English folder-name words for a Lao title: the kind of act, then the English for the glossary words the title
holds, in title order (a fixed word list, no translation model)."""
import unicodedata


def norm(s):
    return unicodedata.normalize('NFC', s or '').replace('ໍາ', 'ຳ').replace('​', '')


GLOSS = [
    ('ທະນາຄານທຸລະກິດ', 'commercial-banks'), ('ທະນາຄານແຫ່ງ', 'bank-of-lao-pdr'), ('ທະນາຄານ', 'bank'),
    ('ເງິນຕາຕ່າງປະເທດ', 'foreign-exchange'), ('ການຟອກເງິນ', 'money-laundering'), ('ກໍ່ການຮ້າຍ', 'terrorism'),
    ('ການຊຳລະ', 'payment'), ('ສິນເຊື່ອ', 'credit'), ('ເງິນຝາກ', 'deposits'), ('ດອກເບ້ຍ', 'interest'),
    ('ເງິນກູ້', 'loans'), ('ຈຸລະພາກ', 'microfinance'), ('ປະກັນໄພ', 'insurance'), ('ຕະຫຼາດຫຼັກຊັບ', 'stock-exchange'),
    ('ຫຼັກຊັບ', 'securities'), ('ຮຸ້ນກູ້', 'bonds'), ('ພັນທະບັດລັດຖະບານ', 'government-bonds'), ('ຜູ້ຖືຮຸ້ນ', 'shareholders'),
    ('ຮຸ້ນ', 'shares'), ('ກອງທຶນ', 'funds'), ('ດູແລຊັບສິນ', 'custodian'), ('ຜູ້ລົງທຶນ', 'investors'),
    ('ອອກຈຳໜ່າຍ', 'issuance'), ('ເປີດເຜີຍ', 'disclosure'), ('ຈັດລຳດັບຄວາມໜ້າເຊື່ອຖື', 'credit-rating'),
    ('ເຕັກໂນໂລຊີ', 'technology'), ('ຕົວແທນ', 'agents'), ('ລະເມີດ', 'violations'), ('ລາຄາ', 'prices'),
    ('ບັນຊີ', 'accounts'), ('ກວດສອບ', 'audit'), ('ກວດກາ', 'inspection'), ('ຄຸ້ມຄອງ', 'management'), ('ອະນຸຍາດ', 'licensing'),
    ('ສາຂາ', 'branches'), ('ທຶນສຳຮອງ', 'reserves'), ('ທຶນ', 'capital'), ('ຄວາມສ່ຽງ', 'risk'), ('ສະພາບຄ່ອງ', 'liquidity'),
    ('ເງິນສົດ', 'cash'), ('ທະນະບັດ', 'banknotes'), ('ແລກປ່ຽນ', 'exchange'), ('ໂອນ', 'transfer'),
    ('ອີເລັກໂຕຣນິກ', 'electronic'), ('ພັດທະນາຊົນນະບົດ', 'rural-development'), ('ສະຖາບັນການເງິນ', 'financial-institutions'),
    ('ການເງິນ', 'finance'), ('ລາຍງານ', 'reporting'), ('ລົງໂທດ', 'penalties'), ('ມາດຕະການ', 'measures'), ('ວິກິດ', 'crisis'),
    ('ໜີ້', 'debts'), ('ຄ້ຳປະກັນ', 'guarantees'), ('ສະກຸນເງິນ', 'currency'), ('ນຳເຂົ້າ', 'import'), ('ສົ່ງອອກ', 'export'),
    ('ໂຮງຊວດຈຳ', 'pawnshops'), ('ເຊົ່າສິນເຊື່ອ', 'leasing'), ('ບໍລິສັດ', 'companies'), ('ຜູ້ບໍລິໂພກ', 'consumers'),
    ('ປົກປ້ອງ', 'protection'), ('ຍົກເລີກ', 'repeal'), ('ສ້າງນິຕິກຳ', 'legislation-making'), ('ໄຟຟ້າ', 'electricity'),
    ('ເຂື່ອນ', 'dams'), ('ແຮ່ທາດ', 'minerals'), ('ອາກອນ', 'tax'), ('ພາສີ', 'customs'), ('ເພີ່ມເຕີມ', 'additional'),
    ('ໂຄວິດ', 'covid'), ('COVID', 'covid'), ('ນະໂຍບາຍ', 'policy'), ('ອັດຕາ', 'rates'), ('ຄ່າທຳນຽມ', 'fees'),
    ('ຂໍ້ມູນ', 'information'), ('ປັບປຸງ', 'amended'),
]


def slug_lo(title, eng, maxlen=60):
    t = norm(title)
    words, pos = [], []
    for lo, en in GLOSS:
        i = t.find(norm(lo))
        if i >= 0 and not any(p0 <= i < p1 for p0, p1 in pos):
            words.append((i, en)); pos.append((i, i + len(norm(lo))))
    out = [eng] + [w for _, w in sorted(words)]
    s = '-'.join(dict.fromkeys('-'.join(out).split('-')))
    return s[:maxlen].rsplit('-', 1)[0] if len(s) > maxlen else s
