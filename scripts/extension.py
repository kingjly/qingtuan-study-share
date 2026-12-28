"""Optional response sheets. These do not add to the automatic exercise count."""
def extra_pages(pack):
    words={w:py for g in pack['characters']['ca'] for w,py in g['words'].items()}
    write={ch for g in pack['characters']['ca'] for ch in g['write']}
    def spelling(row):
        values=row.split()
        assert len(values)==6 and all(len(word)==2 and set(word)<=write for word in values)
        return dict(topic='看拼音写词语',body='每个格子写一个字。写完轻声读一遍，检查偏旁和笔画。',
                    spell=[words[w] for w in values],key=row)
    return {
        'ca':[
            [spelling('海洋 朋友 城市 邻居 难忘 散步'),
             dict(topic='把句子写具体',body='小鸟飞过。它飞过什么地方？怎么飞的？把两处都写进一句话，再加上标点。',lines=2,
                  key='一只小鸟轻快地飞过石桥。写出地点和飞的样子。'),
             dict(topic='写一件小事',body='放学时，小宁看见一只小猫躲在车棚下，外面正下着大雨。小宁想了什么办法？后来怎么样了？用三四句话写一写。不熟悉的字可以用拼音。',lines=5,
                  key='写清发现、做法和结果，例如请老师帮忙给小猫找主人。能按事情先后写，分句加标点。')],
            [spelling('办法 辛苦 世界 胜利 伙伴 游戏'),
             dict(topic='换个说法',body='“这条路这么滑，怎么能跑呢？”换成意思相同、用句号结尾的一句话。再写一句话，劝同伴慢慢走。',lines=2,
                  key='这条路这么滑，不能跑。请慢一点儿，小心滑倒。留意否定意思和劝告语气。'),
             dict(topic='留一张字条',body='星期六上午，小雨来还小杰的书。小杰不在家，小雨把书交给了小杰的奶奶。请替小雨给小杰写一张留言条。想一想，开头和末尾分别写谁？',lines=5,
                  key='开头称呼小杰。正文讲清来还书、把书交给奶奶。末尾写小雨和星期六上午。')],
        ],
        'ma':[
            [dict(topic='列竖式，做验算',body='计算 68 − 39。再用加法验算。用笔标出退位的位置。',space='grid',
                  key='差是 29，用 29 + 39 = 68 验算。借走一个十，十位还剩 5 个十。'),
             dict(topic='列式，再解释',body='有 32 个小朋友，每条船最多坐 6 人。小乐说，租 5 条就够。你同意吗？至少要租几条船？请写出算式和理由。',lines=3,
                  key='32 ÷ 6 = 5（条）余 2（人）。5 条坐不下，余下两人还要一条，至少租 6 条。'),
             dict(topic='找出所有可能',body='小盒里装着一些弹珠，数量比 20 多，比 30 少。每 4 颗分一组，总是余 2 颗。把所有可能的数量写出来，选其中一个用除法检查。',lines=4,
                  key='22 和 26。可以先找 4 的倍数再加 2。检查 26 ÷ 4 = 6 余 2，30 不在范围内。')],
            [dict(topic='列竖式，查错',body='小乐算 47 + 36 得 73。请你重算一遍，用减法验算。说清小乐可能漏了什么。',space='grid',
                  key='和是 83，83 − 36 = 47。个位相加满十，十位要多加 1。'),
             dict(topic='先算要付的钱',body='小明有 50 元。他买了 4 本同样的书，每本 9 元，又买了一支 7 元的笔。钱够吗？如果够，还剩几元？',lines=3,
                  key='4 × 9 = 36（元），36 + 7 = 43（元），钱够，50 − 43 = 7（元）。'),
             dict(topic='把一种分法改成另一种',body='花店把一些花每 7 枝扎成一束，刚好扎成 4 束。改成每 5 枝扎成一束，最多能扎几束？还差几枝就能再扎一束？',lines=4,
                  key='7 × 4 = 28（枝），28 ÷ 5 = 5（束）余 3（枝）。5 − 3 = 2（枝），还差 2 枝。')],
        ],
        'ea':[
            [dict(topic='听一听，画一画',body='家人按第 10 页第 13 项读两遍。听到近处的水果画在左框，远处的水果画在右框。每种画两个。',draw=['近处','远处'],
                  key='Those are pears. These are apples. 左边两个苹果，右边两个梨。'),
             dict(topic='我来提问',body='把几支铅笔放在身边，假装它们是南瓜。用英语问家人这些是什么。再把它们放远，换一种问法。',check='说两句问话，近处和远处都说到。',key='What are these? What are those? 留意两处指示词。'),
             dict(topic='轮流做小主人',body='先向客人推荐三明治。客人不想吃，礼貌地说不，再要一点果汁。主人递过去，客人道谢。交换角色再说一次。',check='有推荐、有谢绝、有新的请求，也有道谢。',key='Have a sandwich, please. / No, thank you. Some juice, please. / Here you are. / Thank you.')],
            [dict(topic='听一听，画一画',body='家人按第 12 页第 13 项读两遍。把说话人和表亲分别养的宠物画进框里。画出特征就可以。',draw=['说话人','表亲'],
                  key='My cousin has a rabbit. I have a cat. 左边猫，右边兔子。'),
             dict(topic='你说我做',body='请家人用手势配合。先用英语请家人擦书桌，再请家人擦窗户。最后说谢谢。交换角色，再听家人的指令。',check='顺序对，听到物品名称就做动作。',key='Clean the desk, please. Clean the window, please. Thank you.'),
             dict(topic='化装舞会上',body='假装爸爸是教师，妈妈是医生。请家人随意指一个人，你用英语说出称呼和职业。再介绍另一个人。',check='让家人换一个顺序指人，再试一次。',key="He's my dad. He's a teacher. She's my mum. She's a doctor. 职业和人物要对应。")],
        ]
    }
