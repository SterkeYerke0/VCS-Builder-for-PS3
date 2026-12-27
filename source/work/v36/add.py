"""objects taken over from the PS2 (their number in the PS2 file) and PSP objects that go"""
ADD={'BEACH':{0x525:'rots met schans',0x330:'zandhopen bouwplaats',0x316:'zandhoop',0x2ed:'zandhoop',0x332:'ramen',0x333:'ramen',0x929:'schans kanaal',0xa92:'kermishek met schans',0x5eb:'dakschans',0xce:('VCN-bord',{524},(0,-.2,0)),0x168:'affichepalen',**{i:'ramen ver' for i in(0x9912,0x9914,0x9954,0x9955,0x9956,0x9957,0x9b78,0x99d5,0x99d6)}},
 'MAINLA':{0x750:'palmen',0x751:'palmen',0x752:'palmen',0x753:'palmen',0x754:'palmen',0xd30:'ramen',0xd31:'ramen',0xc91:'ramen',0xc92:'ramen',0x320:'bak',0x755:'zandschans',0x7b0:'schans kanaal',0x226:('VCN-bord',{952},(0,-.2,0)),0x3ee:'affichepalen',**{i:'ramen ver' for i in(0x95cb,0x95cd,0x960d,0x960e,0x960f,0x9610,0x9695,0x966c)}}}
DROP={'BEACH':{0x5a1,0x46f,3885,2019,1092,1104,4244}}      # wreck (becomes the rocks), sand heap that the PS2 puts 4 m further
# V36: 3885 fence without gap, 2019 low roof ramp, 1092/1104 sand heaps and 4244 planter that the PS2 does not have
# same object, other spot on PS2: {PSP number: PS2 number}
MOVE={'MAINLA':{1500:1159,1501:1160,1502:1161,1503:1162,1504:1163,1505:1164,1506:1165,1530:1189,1472:1131,1521:1180,1520:1179,1523:1182,1522:1181,1518:1177,1517:1176,1565:1224,1566:1225,1519:1178,5941:5984,1823:1376,1824:1377,1825:1378,1798:1354,1799:1353,2691:1928},
'BEACH':{1130:785,1131:786,1132:787,1102:760,1103:759,3246:2268,4242:3063,4246:3066,4243:3064,4240:3061,4239:3060,4238:3059,4245:3065,4241:3062,4236:3057,3454:2550,2265:1640,2429:1751,2417:1739,2406:1728,2407:1729,2428:1750,2427:1749,2404:1726,2409:1731,2408:1730,2102:1570,2115:1579}}
# other picture on PS2, whatever the size {PSP texture: PS2 texture}
ALTIJD={'MAINLA':{607:591,3728:3730,3727:3729,217:217,3459:3467,1487:1485,1688:1688,1155:1140,4361:4404,78:64,2035:2041,1265:1263,3081:3089,67:67,1478:2855,2531:2540,3040:3048,3041:3049},
'BEACH':{835:842,2430:2443,1002:1010,4653:4754,72:56,1834:1849,1945:1962,823:3627,1091:1099,3306:3354}}
UVS={'BEACH':{3306:(.79,1.8)}}                 # other repeat of the picture
MODELTEX={'MAINLA':{3282:{710:391}},'BEACH':{3287:{1110:3824}}}   # same shape, other (existing) picture on the part
# VCN sign: the PSP has an empty white panel there, 10 cm in front of the PS2 sign: 20 cm forward
