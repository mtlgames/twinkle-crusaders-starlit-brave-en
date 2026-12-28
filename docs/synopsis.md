# Synopsis - Twinkle Crusaders: Starlit Brave!!

For translators and reviewers. Numbers in brackets are string ids. Voices, example lines and the term table are in
`docs/style-reference.md`; binding spellings live in `glossary.md`.
"Outside knowledge" marks facts that come from the original works and are not stated in this script.

**Premise.** December 25, the morning after the Holy Night Festival. Synn Sakura, student council president of Ryusei
Academy and reluctant Demon Lord, thought he had saved Ryusei Town: he talked Azel round, beat Bylas, and the Re-Create
(a recurring world-ending event) passed. He wakes up next to a girl he has never seen. Shooting stars are falling
again, heroines from other games, novels and manga have dropped into his town, and fake copies of old bosses guard
magic circles around the Tower of Finis. Synn collects the visitors and his old friends, breaks the circles and climbs
to the "last boss". All of it happens on one day (the phase banners run from Dec. 25 morning to late night).

**Tone.** Festival crossover comedy. Almost every scene is: silly meeting, misunderstanding, somebody insists on a
fight, battle, they join, tutorial skit. The guests play their own running gags from their home works. Quick manzai
rhythm: a fool line, then a short sharp retort (Synn, Taiga and Packy do most of the retorts). Mild lewd humour
(Packy, Helena, Dokuro-chan). Serious only around Azel. The characters break the fourth wall freely, in the story as
well as in the tutorials (game over, save-the-hero logic, "PSP", "demo version", "corner").

**Structure of the files.** `X` ends at "Skip the battle?" (151); `X_end` is the scene after the battle, followed by the
prompt "View the tutorial 'NAME'?" and an optional tutorial skit with Packy. Chapters without `_end` have no battle.
Each repeated line exists once, in the file where it is first used, so some scenes have holes in the dump: see
"Shared lines" below.

**Free order.** The map asks the player to pick destinations, and the scenes agree with that: Yui, Ana, Temari and
Misa's scenes never mention each other's guests; nor do Shana, Rin and Ria's. The phase each scene belongs to has not
been verified. Do not add links between neighbouring chapters that the Japanese does not have ("as Ana said earlier").

## Who is who

| EN (proposal) | JP | Sex, evidence | Who, and home work |
|---|---|---|---|
| Synn Sakura | 咲良シン | male: 僕, "sleeping with a strange man" (102) | Hero. Second-year (432), student council president, half demon, half angel (1600). Landlord of the shabby Grand Palace Sakura for his father (106). Penniless, hungry, loves milk. Twinkle Crusaders |
| Packy | パッキー | male: 俺様, lecherous | Stuffed panda who talks (199, 749, 2407), Synn's familiar and adviser, tutorial host. Adores Ria. Twinkle Crusaders |
| Nanaka Yugiri | 夕霧ナナカ | female: 乙女 (1695) | Soba shop girl, Crusader, fire. Twinkle Crusaders |
| Lolotte Rosenkreuz | ロロット・ローゼンクロイツ | female: お嬢様 (491) | Angel who believes she hides it well (485), Crusader, water. Twinkle Crusaders |
| Misa B. Cristelis | 聖沙・Ｂ・クリステレス | female: 姉上 (1112) | Crusader, lightning. Sees Synn as her rival. Twinkle Crusaders |
| Ria Kujyo | 九浄リア | female: Helena's sister | Third-year (433), former president (173), Crusader, light. Lives beside the academy. Twinkle Crusaders |
| Helena Kujyo | 九浄ヘレナ | female: お姉ちゃん (2096) | Chairwoman of the academy, Ria's elder sister, gropes everyone. Twinkle Crusaders |
| Shio Asukai | 飛鳥井紫央 | female: この娘 (1111) | Shrine girl with a naginata who talks like a samurai. Calls Misa 姉上 although their surnames and homes differ (1158, 2732). Twinkle Crusaders |
| Riesling Toyama | リースリング遠山 | male: じいや (553) | Lolotte's butler and bodyguard, ex-mercenary (134). Twinkle Crusaders |
| Sally(-chan) | サリーちゃん | female: 女同士 (1758) | Small greedy demon who lodges at Synn's (1665). Twinkle Crusaders |
| Azel | アゼル | female: lives in the girls' dorm (1370-1372, 1511), 彼女 (2024). Speaks like a man | High-ranking angel, last night's enemy and Synn's friend. Twinkle Crusaders |
| Macaroon | マカロン | female, by voice (あたし) and by her battle title IMPERIAL VALKYRIE | Loud little girl who calls Synn お兄ちゃん (no blood tie stated here). Twinkle Crusaders |
| Bylas, Ardin, Soltia | バイラス, アーディン, ソルティア | male (俺); male (大男, オッサン 773, 788); female (ケチな女 1420) | Demon bosses of the first game. Here they are copies. Twinkle Crusaders |
| Irea | イレア | unknown from this script | Speaks only the last narration (2392-2397). Twinkle Crusaders |
| Taiga Aisaka | 逢坂大河 | female | Tiny, violent third-year of Ohashi High (174, 432), the "Palmtop Tiger". Toradora! |
| Feena Fam Earthlight | フィーナ・ファム・アーシュライト | female | Princess of a kingdom on the moon (349). Graceful, competitive, helpless before cute girls. Yoake Mae yori Ruriiro na |
| Dokuro Mitsukai (Dokuro-chan) | 御使井ドクロ | female, says ボク | Angel from the future, middle schooler (434), kills and revives with a spiked bat. Bokusatsu Tenshi Dokuro-chan |
| Yui Inaba | 稲羽結衣 | female: 女の子 (713) | Glutton; turns into the "warrior of hope Flya Donut". Flyable Heart |
| Suzuno | すずの (credits: 雪代すずの) | female in her home work; here only あなた and 精霊 | Ghost, or spirit as she insists (710), whom most people cannot see (666). Wears nothing (1955, 2376). Flyable Heart |
| Ana Coppola | アナ・コッポラ | female: 女の子 (781) | Elementary schooler, proper young lady, hides her surname and that she speaks no English (859, 902-904, 946, 1259). With Frusciante, her dog. Ichigo Mashimaro |
| Temari Tokura | 十倉手鞠 | female: 女の子 (1068) | Deadpan computer whiz in a self-made magical girl suit, "Rabical Temarin". Tetote Trion! |
| Crystal Hoshikawa (Crys) | 星河クリスタル (クリス) | female | Clumsy apprentice fortune-teller. Ohime-sama Navigation, reader corner of Dengeki G's Magazine |
| Chelsea Arcot | チェルシー・アーコット | female: か弱い乙女 is said of those she guards; ドジっ娘 (1547) | Temple knight, superb sword, trips and gets lost. Shukufuku no Campanella |
| Shana | シャナ | female: この偉そうな女 (1786) | Flame Haze, blunt and proud, melon bread. Shakugan no Shana |
| Rin Tohsaka | 遠坂りん | female: 14-year-old schoolgirl (2042) | Cat-eared magical girl version of Fate's Rin (hiragana りん). Fate/stay night |
| Saber | せいばー | treat as female: Fate's Saber; no proof in this script | Fairy-sized "engraved spirit", Rin's partner, polite and stubborn. Fate/stay night |

Only mentioned: Kitamura (170-173, former president of Taiga's school, male), "that hateful woman" (169, the next
president), Taiga's first "dog" (163, 201, 209-210), Dokuro-chan's own Sakura-kun (boy, 1582-1585, 1633) and Zakuro-chan
(2099), Pasta (a cat-eared demon girl Ardin dotes on, 843), Odelock and Melilot (137, 140), Emilina (Lolotte's
friend, 516), Dr. Kururi (657), Taka-chan (1022), "that shut-in" in the library (1898; probably Melilot, the librarian:
outside knowledge). Animals: Frusciante the dog (sex not stated: avoid he/she), Sasami the hen (270), Tontoro the piggy bank (502).

## How they address each other

| Person | JP form | Used by |
|---|---|---|
| Synn | 魔王様 (rarely シン様 1696, 2746) | Packy |
| | あんた, 駄犬, 駄犬２号, 駄犬セカンド, 駄犬弐号機, 馬鹿犬, バカ犬, スケベ犬 | Taiga |
| | シン | Feena, Nanaka |
| | シン君 | Ria |
| | シン様 | Riesling |
| | シン殿 | Shio |
| | 会長さん | Lolotte |
| | カイチョー | Sally (Yui copies her: カイチョーさん 641) |
| | 咲良クン | Misa |
| | サクラくん | Dokuro-chan (her own boyfriend-victim has the same name) |
| | 咲良さん | Temari, Chelsea |
| | お兄ちゃん | Macaroon |
| Packy | パッキー: Synn. パッキーさん: Misa, Suzuno. パッキー君: Dokuro-chan. パーちゃん: Ria (2847). パンダちゃん: Macaroon (2407). モノクロ: Taiga (749) | |
| Taiga | 逢坂さん: Synn (one try at 大河 is slapped down, 366-367). 大河: Feena. 大河ちゃん: Yui. タイガーさん: Lolotte. She hates "Tiger" (110) | |
| Feena | フィーナ: Synn, Taiga (no honorific, agreed on in 355-372). お姉様: Ana. 姫様: Packy, Temari | |
| Lolotte | ロロット: most. お嬢様: Riesling. ロロットちゃん: Ria. 馬鹿プードル: Taiga (537) | |
| Yui | 結衣さん: Feena, Suzuno, Ana. 稲羽さん: Synn, Temari. 結衣: Sally | |
| Suzuno | すずのちゃん: Yui | |
| Ana | アナちゃん: Synn, Feena, Yui, Dokuro-chan. アナさん: Temari (1264) | |
| Temari | てまりん: Yui, Taiga, herself. 十倉さん: Synn, Chelsea | |
| Crys | クリス: Synn, Taiga. クリスちゃん: Yui, Ria, Helena, Dokuro-chan, Packy. クリスさん: Chelsea, Synn once (2105) | |
| Chelsea | チェルシー: Synn. チェルシーさん: Temari. チェルシーちゃん: Dokuro-chan | |
| Dokuro-chan | ドクロちゃん: everybody and herself. ドクロさん: Chelsea (2135) | |
| Nanaka | ナナカ: Synn, Sally. ナナカちゃん: Yui, Ria. ナナカさん: Feena. ソバ: Packy (1741) | |
| Sally | サリーちゃん: everybody and herself | |
| Shana | シャナちゃん: Yui, Packy (she objects, 1863, 1871). She says お前, お前達 | |
| Rin / Saber | りん, せいばー to each other | |
| Ria | リア先輩: Synn, Nanaka. お姉さま: Misa (2593, 2618). 先輩さん: Lolotte. リアちゃん: Packy. リアさん: Chelsea | |
| Helena | ヘレナさん: Synn. お姉ちゃん: Ria. 先生: Crys (2117) | |
| Misa / Shio | 聖沙: Synn, Nanaka. 聖沙ちゃん: Ria. 姉上: Shio. 紫央ちゃん: Synn, Nanaka. 紫央: Misa | |
| Azel | アゼル: Synn. アゼルさん: Feena, Temari. アゼ公: Packy (392) | |
| Macaroon | マカロン: Synn. チビスケ: Packy (2405) | |

## Late reveals

Do not give these away before the file named.

| What | Hints before | Revealed in |
|---|---|---|
| The speaker ？？？ (374-380, 947-951) is Azel | Synn and Packy avoid the name: 332-333, 899, 1369-1372, 1511, 1607-1609 | speaker label アゼル at 1559, end of `pj_1505_chelcy_end`; met face to face in `pj_2181_azel` |
| Azel is a woman | she lives in the girls' dorm | "her" is safe from 1369 on; before that keep "someone", "the one who" |
| The returned bosses are copies made from feathers | 329-331, 895-899, 948 | 331 already says "fake"; never call Bylas a fake during the fight (246-300) |
| Azel was controlled too, and half wanted to be stopped | 2191, 2193-2194 | `pj_2206_azel_end` (2213-2222) |
| The boss in the tower is Macaroon | ？？？ and Azel speak of 主 "the Lord" without sex or form | `pj_2250_makaron` (2262) |
| Macaroon was only a puppet as well | 2278 | `pj_2285_makaron_end` (2309-2315) |
| The guests turn on Synn, so the final battle is Crusaders against everybody | nothing | `pj_2285_makaron_end` (2321 on) |
| The puppet master is never found; the story stays open | nothing | `pj_2390_makaron_end2` (2392-2397) |

Keep vague because the script does: the owner of the feathers (332, 899), Taiga's first dog (163, 209; no name), Kitamura
and "that woman", what everyone sees when Yui, Nanaka or Rin transforms (1052, 1724-1733, 2723-2724: nudity, never
said outright), and who Irea is.

## Shared lines

One string, several scenes: the English must fit all of them. Neutral wording, no names, no "he" or "she".

| id | JP | Scenes (id of the line before) |
|---|---|---|
| 67 | 「……」 | 33 places, 13 speakers |
| 73 | 「あ、あの……」 | Synn to Taiga (72), Synn to Suzuno (671) |
| 122 | 「おお！」 | Synn, Lolotte: tutorials |
| 124-146, 149 | the whole Synn EX talk | first Synn tutorial and again in the EX tutorial after 2839 and 2886 |
| 146, 148, 149, 326, 1659 | tutorial sign-off | see "Tutorial sign-off" below |
| 166 | 「どうしたの？」 | Synn to Taiga (165); Synn to Temari, who interrupts (1310); **Yui to Synn, first line of the Chelsea chapter, answered by 1368**; Taiga (1938) |
| 216 | 「ええ!?」 | Synn (215, 416, 1800), Feena (1289) |
| 277, 508, 787, 1326, 1403 | 「えっ」 「え？」 「えっ？」 「え……」 「えっ!?」 | many speakers, surprise |
| 427 | 「ぴぴるぴるぴるぴぴるぴ～♪」 | also the first line after the first Dokuro battle (Synn: "She revived again!" 445), 1641, 1768 |
| 438, 451, 494, 770 | shrieks | Dokuro-chan, Taiga; Dokuro-chan, Shio; Taiga, Feena; Ana twice |
| 664 | 「そんな理由かよ」 | Packy after "I didn't pay" (663) and after "I can't go in, it's the girls' dorm" (1372) |
| 670 | 「そんな……」 | Suzuno (669, disbelief), Feena (1326) |
| 720 | 「ふむふむ」 | Yui, Synn |
| 844 | 「そ、そうだったのかー」 | Synn (843, 2557, 2861) |
| 943 | 「ええ」 | Feena agrees (942); Synn agrees (2496) |
| 973 | 「こんにちは～」 | Feena to Temari (972); **Synn on entering the soba shop, answered by 1662** |
| 977 | 「……！」 | Temari, Synn, Chelsea, Azel |
| 1007 | 「なるほど……」 | Synn (1006, 2424) |
| 1014 | 「てまー」 | Temari's greeting (1013) and her battle cry in answer to Synn's 1045 |
| 1195, 1266, 1256, 2518 | 「おお!!」 「わあ！」 「ムムム……」 「へえ～～」 | see the speaker column of the dump |
| 1207 | 「ぎくっ」 | Crys twice; Rin and Chelsea when Temari and Yui guess they are lost (2354, 2355) |
| 1249 | 「もちろん！」 | Crys: love fortunes, sure (1248); Synn: have we got the power, sure (1795) |
| 1828 | 「うるさいうるさいうるさい！」 | Taiga, then Shana, one straight after the other |
| 2384 | 「おーー！」 | the crowd, three times |
| 2399, 2400 | retry prompt with hint; おつかれさまでした。 | after any lost battle; end of the mode |
| 2431 | 「本当に？」 | Macaroon, Ria: "are you sure you need no repeat?" |
| 2757, 2759, 2770-2788, 2792-2798 | Packy's and Sally's explanations | both versions of the Extra Attack tutorial |

**Tutorial sign-off.** Three boxes, one sentence: "NAMEと――" (240, 325, 554, 734, ...), Packy's 148 「パッキーの――」, then 149, 326,
1659 or an own line 「チュートリアルコーナーでした」. English must work in that box order: "This was Taiga and--" / "--Packy's--" /
"--Tutorial Corner!". Exceptions: Riesling (555), Ana (892), Misa/Packy/Shio (1177-1179), Dokuro-chan (1658-1659), Sally hijacks it (1739), Shana does it alone (1891), Rin,
Saber, "by Packy" (2079-2081), Ria, "Helena's" (2178-2180), Lolotte and Riesling (554-556).

## Taiga in the wrong bed
scripts: pj_0059_taiga.json pj_0152_taiga_end.json

Synn narrates the happy ending of the first game (61-64), then wakes on December 25 beside Taiga, who is asleep and in
uniform. She takes him for her usual dog, starts to undress, sees a stranger, and wrecks the apartment while Synn begs
her to spare the building he looks after. A tiger rises behind her ("the Tiger of the fight between dragon and tiger",
109, a ruby line and a play on 大河/タイガー) and she roars that she is not "Tiger". After the battle Synn calmly repairs
the paper doors and mats, and his thrift (もったいない, 162-163) reminds her of somebody she does not name. They work out that
their schools do not know each other, that she was on her way to a graduation in spring, and that shooting stars are
falling again: the Re-Create has pulled her here. She makes Synn "mutt no. 2" (201) and sets off to beat the last boss.
Setups: 駄犬 numbering (201, 208, later 263 "Ver2.0", 441 "弐号機" after Evangelion), "etc. etc." 以下略 (196, again 354),
Synn's self-introduction as president (98, 168, 343, 642, 1017), キリリッ (168). Tutorials: Synn (111-150, with the list
of helpers his big attack may call) and Taiga (217-240, plug for Toradora!).

## Bylas in the garden
scripts: pj_0241_fina.json pj_0327_fina_end.json

Synn wants to gather friends and information; instead Bylas, whom he beat the night before, bursts into his garden and
ruins his vegetables. Taiga charges, a hen crosses her path, she takes it for her parrot Inko-chan and falls (270-273).
Feena stops Bylas's fist with her sword and joins as if it were a tea party. Beaten, Bylas dissolves into feathers: he was a fake,
and Synn and Packy guess who made him but do not say it (332-333). Feena introduces herself as a princess from the moon;
Taiga bans polite speech on pain of a 100 yen fine (363) and demands "Taiga-sama" from Synn. A hidden voice announces more
assassins (374-380). Jokes: 汚名挽回 (291) mixes up "clear one's name" and "restore one's honour", corrected by Packy (292); "why
does the last boss never attack early" (244); a net meme, "どう見ても～です。本当にありがとうございました" (341); "Kaguya-hime!" (350). From 364
on Feena speaks casually to Taiga and Synn, but stays polite to strangers.

## Dokuro chan looks for Sakura kun
scripts: pj_0381_dokuro1.json pj_0444_dokuro1_end.json

A girl with a halo searches drains and street lamps for "Sakura-kun", offering to eat his "top-secret sausage" (394). Synn is
a Sakura too and answers. Everyone misreads the sausage: ruling D10 makes the original's innuendo a sausage dog that Synn
shields with his arms (419-421). Dokuro-chan calls him a silly boy, smashes him
with a spiked club and revives him with her spell (427). It really was a fish sausage (428). She calls Taiga a grade
schooler (410), which decides the fight: Taiga is a third-year, a year above Synn (432). After the battle Taiga snatches
the halo, sharp as a mash-up of famous swords (455), and Packy flings it away. Without a halo an angel gets a terrible
stomach ache, so Dokuro-chan runs off holding her behind (461-465). Pun: 合い挽き "mixed mince" (443), which also sounds like
a lovers' tryst: she will mince the two together. Payoffs: 1576-1593, where she comes back and takes revenge on Packy.

## Lolotte and the piggy bank
scripts: pj_0470_lolltte.json

A car nearly runs Taiga over: the butler Riesling is bringing Lolotte, who saw the stars from afar and came at once because
Emilina was worried (516). Lolotte denies being an angel before anyone asks (485) and gets Taiga's name wrong. Her proverb
goes badly wrong: 前門の虎、後門の狼 becomes 前門の虎、肛門のタイガー (492), 肛門 "anus" for 後門 "rear gate", and she shocks herself (493). In the scuffle her piggy
bank Tontoro breaks; Riesling mends it in a flash, Taiga breaks it again to see it once more, and it turns into a contest
that Riesling finally concedes for the pig's sake (531). Helena pops up from nowhere for one line and hands out a trophy (526,
a Yu-Gi-Oh! Kaiba-style cry, 玉砕！粉砕！大喝采！). No battle. Taiga calls Lolotte "stupid poodle" (537; プードル for ロロット, denied in 538). The tutorial (539-556) covers her two EX attacks; Riesling
was listening all the time.

## Donuts and the Tasty Treat Troop
scripts: pj_0557_yui.json pj_0655_yui_end.json

Hungry, the party stops at a donut shop where Yui, stranded from another world, has taken a job in order to eat. She lets slip
"here" and "there" (582-584), which Feena notices (682). Taiga wants every limited special donut, the very ones Yui and Sally have
hidden for themselves. The two of them are the 美味しいもの食べ隊 (621: 隊 "squad" and 食べたい "want to eat"), and Sally offers a duel, then leaves Yui
to it. Suzuno, a ghost only some can see, decides that a president who is Demon Lord must lead the "evil student council" and has
Yui transform into the warrior of hope Flya Donut (653-654, a parody of magical girl teams). After the fight Synn
shares the donuts, everybody eats, and Yui, just fired, comes along. Running jokes: a student council president must wear a
topknot (647, 658, 675-680), Yui's samurai-film Japanese (607, 633 殿中でござる, 673 with Synn's answer 674 "Kin-san"), Synn quoting Nanaka's
food knowledge (566, 591-593), his empty purse (571-572), "I didn't pay anyway" (663). The tutorial ends by admitting that Flyable
Heart has no legendary warriors at all (737-738).

## Ana and the cat girl mix up
scripts: pj_0739_ana.json pj_0893_ana_end.json

Taiga, tired of walking, discovers with Feena that Packy is nice to squeeze (753-758); a cry for help follows that is not his.
In the park the demon Ardin, out of his mind, is chasing Ana and her dog Frusciante, taking her for his beloved Pasta. Feena saves her and
at once melts: she strokes, hugs, wants to take her home (817), and Ana finds this strangely familiar (815; at home an older
girl does the same). Ardin then mistakes Taiga for Pasta as well; Packy concludes he sees every little girl that way (843), which
enrages Taiga. Ana wants to leave, but the dog wants to play. Beaten, Ardin also turns into a feather. Ana swallows her
surname (902-904), then cries out when it is shown anyway (946: the scene's join card or text gives her full name). Frusciante
chases Taiga (918-930). Setup: feathers (744, 899) pay off in 1933 and 1996. The hidden voice calls them "replicas" and asks for a decision (947-951).

## Temari at the school gate
scripts: pj_0952_temari.json pj_1046_temari_end.json

Synn shows off his academy. At the gate a girl in a rabbit magical girl suit types at a crazy speed (964 てまてま, the
sound of the keys and her name). Temari is hacking the academy's security to look at the Tower of Finis, the source of a GOD class
energy; the "firewall" around it is a ring of magic circles, which must all be broken (1003-1006). That is the goal of
the middle of the game. She introduces herself as a magical girl, admits to being an ordinary student ("not a lie, a wish", 1026),
and asks for a full-power fight to test the suit. It cannot stand full output (1050); she suspects Synn of hoping it would tear and is
disappointed that he was not (1052-1054). She heard about the Re-Create from Helena over tea and gives everyone cheese kamaboko
sticks (ちーかま, 1060-1066). Running gags: deadpan jokes, ちーかま (1080, 1454, 1844, 2373), "as calculated" (1804, 2038), curiosity about data. The
tutorial (1067-1090) opens with an invented plot for Tetote Trion! and admits that all but the title is a lie (1071).

## Misa meets a real princess
scripts: pj_1091_misa.json

Shio ambushes Feena because she sensed a strong opponent; Feena parries and, according to Packy, cut only the elastic of her underwear
(1103). Before they can start for real, Misa runs in, scolds Shio and forces her head down to apologise until it nearly comes off (1117). Then she sees Feena, whom
she takes for a lady out of a fairy tale, and drifts into poetry (1122-1136). When Feena turns out to be a princess, Shio wants to
commit seppuku over the diplomatic incident (1135-1141) and Misa asks why Synn, of all people, spends his holidays with
her. Feena finally shouts them down, and Misa finds even that thrilling (1149). Both join. No battle. Running jokes: Misa's rivalry with
Synn (1167-1170, 2587, 2340), Shio's thin damage (1173-1176, 2734-2738).

## The fortune teller on the hill
scripts: pj_1180_kuris.json pj_1298_kuris_end.json

Looking for a magic circle, the party finds Crys's stall, open in winter in a spot with no customers. Her crystal ball rolls away
and breaks; she has spares. Taiga and Temari suspect her of guarding the circle, but she is only there because a fortune told her
to be. Yui and Ana are amazed that she knows they are hungry and, although foreign, speak no foreign language (1257-1262): she
overheard them. The real reading shows everyone sad, so she keeps drawing until the ball says that fighting them will change fate (1284-1285).
Afterwards Yui smashes the circle in passing (1315) and the new reading shows everybody smiling, with Crys among them.
Temari calls her a chosen hero, "I just wanted to say it once" (1325-1329, Dragon Quest IV wording). The last ball rolls
off towards the sea. Her doom reading and "change your fate" come back in 2202, 2281 and 2382. Tutorial: 開占学園 (1340) puns on the
famous school 開成; "the dark-skinned sister who heals" (1341) is Minea from Dragon Quest IV; bombs borrowed because they are round (1353); red or blue wire (1361).

## Chelsea and Soltia at the dormitory
scripts: pj_1367_chelcy.json pj_1505_chelcy_end.json

The scene opens with 67 and Yui's 166 "What's wrong?", which 1368 answers: Synn is brooding in front of the girls'
dorm, where "that one" would be if he is wrong; he cannot check, since boys may not enter (1369-1372, then 664). Chelsea stands there, striking
and stern, takes one step and trips over nothing. The circle runs wild and Soltia appears, called back by "the will of God". Chelsea guards
Yui with her body, cuts every spell out of the air, and, on request, slices Temari's cheese sticks and Yui's snack into fair
shares, counting the enemy (1451-1465). Pun: 冥土の土産 "a gift for the next world" (1420), heard by Yui as メイドの土産 "a maid's souvenir" (1427-1428). Beaten,
Soltia vanishes as a feather and warns that it lives on in others. Chelsea came of her own will after the stars, and got lost (1537-1546). Temari diagnoses
"gap moe" (1523) and Yui worries about her own lack of character (1549). At the end the hidden voice is labelled Azel for the first time (1559-1567). Running
joke: wrong direction (1557) returns in 2355.

## Dokuro chan at the pool
scripts: pj_1568_dokuro2.json

Indoor pool. Yui wishes for a swimsuit; Taiga notices that a grade schooler (Ana, by the context) beats her in the chest, and both girls deny everything when
Feena asks why they are rubbing theirs (1570-1573). Dokuro-chan attacks "Sakura-kun", misses, and explains that she was sent by
Rurutie to kill a traitor angel who wants to wreck the world, whose name she forgot. She avenges herself on Packy (1591-1593). Asked who is behind
it, Synn says: his friend, who accepted this world only last night (1607-1609). The others are sure there is a reason and promise
to talk to that friend with him (1610-1616), while Dokuro-chan swims lengths. This is the first warm moment of the story; let it stand.
She joins because it is more fun and breaks the circle on the side. No battle. Tutorial: her EX attack is wood glue (1645-1658), which
Packy misunderstands; she is head of the Wood Glue Club in her own work.

## Nanaka and the empty soba shop
scripts: pj_1660_nanaka.json

Synn greets with 973, Nanaka answers that the shop is closed: Sally has eaten everything. She eyes the pretty girls Synn has brought and he denies
too much (1673-1680). She wants to go shopping for the guests, but Frusciante dives under her skirt; Packy says someone who transforms in public need not blush
(1694-1696). Yui, Temari and Ana, who want to see a transformation, coax her into it in spite of Synn's
warning. It is spectacular for the wrong reason (1724-1733): nobody says it, everyone declines, and Yui wonders whether she looks
like that too (1729), which Suzuno, permanently undressed, does not understand. Nanaka notices nothing and is full of
energy. No battle. ハッキリ、くっきり、ドッキリ (1725) is a rhyming triple. The tutorial (1737-1760) is taken over by Sally's food show 美味しいもの！万才 (1739, parody of the TV programme 食いしん坊！万才).

## Shana and the melon bread
scripts: pj_1761_syana.json pj_1821_syana_end.json

A dark, deserted place; the girls are afraid of ghosts, and one appears. Taiga orders Crys, "the medium", to act ("I'm a fortune-teller!",
1774-1775). Shana explains the light is a Torch, harmless and doomed to go out. She has come by her own will to destroy the cause and doubts that people who fear
ghosts will be any use. Crys runs to stop the quarrel, trips, and hits Shana in the face with the crystal
ball (1806-1812), which Shana takes for a sneak attack. After the battle Taiga and Shana call each other small and shout the same catchphrase one after the other
(1828; both girls own it in their home works; cf. 274, 1860). Shana takes out her melon bread, the hungry party stares, she gives in and offers
half, and it is gone before she gets a bite (1836-1860). Synn offers her milk. Payoff: 2370-2371. In the tutorial she forbids -chan and
threatens Packy, who has let slip that she cannot do housework (1888).

## Rin and Saber at the library
scripts: pj_1893_rin.json pj_1987_rin_end.json

Crys's ball pointed to the library, but there is no circle; a long joke about finding Synn's dirty books follows (1902-1916). A shooting star
crashes in and leaves a glittering fragment, like the feathers but different. Outside, Rin and Saber have just beaten a demon; they notice the
fragment and the three feathers and take the party for rivals in the "Magical Girl Jewel War". Temari asks Rin whether she is
not ashamed of her magical girl clothes (1961-1962). Beaten, Rin finds that the feathers are not fragments of the Jewel Sword (1999), that Saber
was mistaken and that she has attacked strangers. Temari points out that the fragments may lie where they are all going; "she"
(2024, Azel) may have them. Rin and Saber join; Temari: "Just as calculated" (2038). The tutorial presents an over-excited 14-year-old
cat-eared Rin and an embarrassed Saber ("even on the PSP", 2043), and hides a weakness behind coughing (2074-2075).

## Ria and Helena at the mansion
scripts: pj_2082_ria.json

The Kujyo mansion beside the academy. Ria apologises for being late: small troubles everywhere. Helena greets her by tickling
her, and Crys takes this for the famous "tickle fortune-telling" (2106; おっぱい占い, rebuilt under D10) and asks to be taught. Dokuro-chan volunteers, Chelsea protests
and becomes a victim, Synn passes out with a hiss (2131). Ria stops it, is told it is all her fault for being so outrageously
ticklish (2147, けしからん), and is caught herself (2152-2155), while Ana looks on with a beating heart: grown-ups are amazing (2156). No battle, no plot: keep it silly
and light. In the tutorial Packy hopes for time alone with Ria and is cut off by Helena (2158-2160, 2180).

## Azel at the Tower of Finis
scripts: pj_2181_azel.json pj_2206_azel_end.json

All barriers are gone. Azel bars the way: the tower divides the worlds, and the Lord has ordered her again to turn everything to nothing.
Synn cannot understand it, she had overcome this once; she says she must act before her body breaks, and tells them to leave. Then every
guest says a line in turn (2197-2205), each in her own manner: Taiga rude, Temari in mathematics, Crys about changing
fate, Chelsea with 星に導かれし者達. Synn closes with the title, "turn these glittering stars into courage" (2205). Beaten, Azel sees that the stars still fall:
someone else was called as well, and "revelation" is a nice word for brainwashing (2213-2215). Synn and the others think the feathers were
her cry for help and the guests the friends she had wished for (2217-2221); she denies it, weakly. Shana and Rin correct her "you" to "we"
(2225-2226) and she comes along. Play it straight. The tutorial makes fun of her stiffness (2232-2238).

## Macaroon and the end of the festival
scripts: pj_2250_makaron.json pj_2285_makaron_end.json pj_2390_makaron_end2.json

Top of the tower, everyone together. The great being who controlled Azel is the little loudmouth Macaroon, who has clearly practised her villain speech
(2259-2264). Azel is mortified to have been the puppet of "this" (2267-2269). The power is real, though: she too is being used. After the battle Synn
narrates a beautiful farewell in which his comrades dissolve into the sky as STARLIT BRAVERS (2286-2292, ruby line 2290), and Taiga
hits him: nobody has gone anywhere (2293-2295). The guests are itching for a proper fight. Macaroon remembers only
her part-time job. Asked where the great Demon Lord is, then, she points at Synn (2321-2325). All turn on him,
the four Crusaders arrive to rescue him (or, in Misa's case, to make sure she is the one who beats him, 2340-2341), and the guests line up against each other too, because Rin
cannot admit she does not know the way home (2351-2359). Everyone gets one last gag: melon bread, cheese
sticks, Suzuno's clothes, Crys's horrible forecast. Battle royal, cheers, credits. Coda (2391-2397): Irea notes that God, the one who
chose Azel and the one behind Macaroon are still unknown. 2398-2400 are system messages (BRAVE MODE unlocked, retry with hint, thanks).

## Tutorial corner and BRAVE MODE
scripts: pj_2401_makaron_tu.json

One big file with the tutorials of the title menu, in this order. It is told as a TV or radio show with a set cast, feedback lines for right and wrong
choices, and pop-in lines when something special happens in the practice battle. Clear instructions come first, jokes second; use the
words that stand on the battle screen (see the Terms in `work/voices.md`).

- **2402-2433 Macaroon's EX Attacks.** Macaroon, Packy, Synn. Packy steals her opening line. 2434 is a debug message ("if you get here, it's an error"). 2435-2437 are data.
- **2438-2559 Basic battle.** Ria teaches Synn: HP, STUN, EX (kept for later), the timeline and ACT, attack or charge, the guides (Synn thinks he has doubled, 2482, 2492). 2508-2532 answers to the player's choices, incl. Ria's fake tears (2522); 2534-2559 pop-ins: Unison, Rumble, Rocket Start.
- **2560-2678 Unison Attack.** Radio-show opening with a letter from "Milk Banzai-kun of Ryusei Town" (2560; surely Synn). Ria, Packy, Nanaka, Lolotte, Misa. Elements and the five guardian angels (2572-2576; 2576 lacks its opening 「 in the original), rock-paper-scissors, unison zone. 2643-2659 answers, 2660-2678 pop-ins.
- **2679-2717 Rumble Attack.** The same cast plus Synn, who narrates in a flat voice and is told off (2684-2685). ガチンコ chorus (2680-2683). 2707-2716 answers.
- **2718-2763 Assist.** No Ria: Packy, Synn, Shio, Nanaka, Misa. 2718 is the Dragon Ball "it goes on just a little longer" line; 2754-2755 belong to a demo version, 2756 to the full game; 2760-2763 TV farewells (a film critic's "sayonara" three times, then a Sunday anime sign-off).
- **2764-2815 Beware of Extra Attacks.** Sally as guest star. Two versions share many lines: with Ria (2764-2799) and without her (2800-2815, with Nanaka and Synn). 魔界通販 mail order that always blows her up (2778-2783). Packy's cry 2797.
- **2816-2857 Attack with Extra Attacks.** All five Crusaders and Packy. The button ring, each Crusader's skill (2835-2839), the enemy's boundary field (2840-2846), then the choice to go on (2851) or repeat (2852).
- **2854-2889 More EX Attacks.** Charged versions and Lolotte's choice of button, Ria's 倍プッシュだ (2883, from the gambling manga Akagi). After 2886 the old Synn talk 125-145 is played again. 2889-2891: Synn faces Sally, who has fallen asleep waiting.
- **2892-2897 BRAVE MODE.** Taiga welcomes the player to the bonus battle mode, politely at first, then in her own way (2896-2897).

## System and leftovers
scripts: pj_0000_title.json pj_0010_map.json pj_2908_TUTORIAL04.json pj_2909_TUTORIAL05.json pj_2910_TUTORIAL06.json pj_2911_TUTORIAL07.json pj_2912_TUTORIAL08.json eboot.json param.json bv_sb002_nan1.json

No story. The `pj_` files here hold only labels and keys (status `data`, not translated). `eboot.json` has save, load, install,
Memory Stick and network messages in the small system dialogs (five lines of 22 characters), the disc and save titles, the default greeting on the
player card (elf_1917a8) and two keyboard prompts; its character names are lookup keys, not text. Plain, short console English; keep `{lf}`, `{tab}` and the `%d`, `%s`, `%x` fields. `param.json` is the
disc title. `bv_sb002_nan1.json` holds three of Nanaka's shouts that are treated as data.
