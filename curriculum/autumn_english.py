"""New 2A exercises. Shuffled picture order, linked listening, replies and family talk."""
from .core import clip
from .autumn import oral,parts,choice

# Printable labels, drawing ids, then natural phrases for the audio strip.
SCENES="""01|叔叔:uncle:My uncle|阿姨:aunt:My aunt|表亲:child:My cousin|爸爸:dad:My dad
02|猫:cat:A cat|仓鼠:hamster:A hamster|狗:dog:A dog|兔子:rabbit:A rabbit
03|猴子:monkey:A monkey|老虎:tiger:A tiger|熊:bear:A bear|长颈鹿:giraffe:A giraffe
04|橙子:orange:Oranges|南瓜:pumpkin:Pumpkins|苹果:apple:Apples|梨:pear:Pears
06|三明治:sandwich:A sandwich|蛋挞:tart:A tart|果汁:juice:Some juice|酸奶:yogurt:Some yogurt
07|画画:draw:Draw|读书:read:Read|写字:write:Write|唱歌:sing:Sing
08|窗户:window:Clean the window|书桌:desk:Clean the desk|门:door:Clean the door|椅子:chair:Clean the chair
09|农民:farmer:A farmer|厨师:cook:A cook|医生:doctor:A doctor|护士:nurse:A nurse"""

# Each pair contains two independent details. The order of mentions changes across variants.
CLUES="""01|谁高，谁矮|叔叔/阿姨/表亲|个子高的是/个子矮的是|My cousin is short. My aunt is tall.|12|My uncle is tall. My cousin is short.|02|tall 表示高，short 表示矮。先分清亲人，再对照高矮。
01|分清两个人|叔叔/阿姨/表亲|第一位亲人/第二位亲人|She's my cousin. He's my uncle.|20|He's my uncle. She's my aunt.|01|不要只听 he 和 she，听每句最后的称呼。
02|宠物的大小|猫/狗/仓鼠/兔子|大的是/小的是|My hamster is small. My dog is big.|12|My rabbit is big. My cat is small.|30|big 和 small 前面各有一只宠物。
02|谁养了什么|猫/狗/兔子|我有/我的表亲有|My cousin has a cat. I have a rabbit.|20|I have a dog. My cousin has a rabbit.|12|I 是说话人，my cousin 是表亲。听完再把宠物送回家。
03|长短和部位|尾巴/脖子/耳朵|第一个说的部位/第二个说的部位|It has a long neck. It has a short tail.|10|It has long ears. It has a short tail.|20|别只听长短，neck、tail、ears 分别是脖子、尾巴和耳朵。
03|听清两种动物|猴子/熊/长颈鹿/老虎|说到尾巴的动物/说到脖子的动物|The giraffe has a long neck. The bear has a short tail.|12|The monkey has a long tail. The giraffe has a long neck.|02|tail 是尾巴，neck 是脖子。按题目问的顺序填。
04|近处和远处|苹果/梨/南瓜/橙子|手边的篮子/远处的篮子|Those are oranges. These are pears.|13|These are pumpkins. Those are pears.|21|these 指近处，those 指远处。先报出的不一定离你近。
04|水果摊找位置|近处/远处|苹果摆在/南瓜摆在|These are pumpkins. Those are apples.|10|Those are pumpkins. These are apples.|01|听清 apples 前面是 these 还是 those，另一句说的是 pumpkins。
06|接受还是谢绝|果汁/酸奶/蛋挞/三明治|主人先推荐/客人最后选|Have some yogurt. No, thank you. A tart, please.|12|Have a sandwich. No, thank you. Some juice, please.|30|听到 No, thank you，说明客人没有接受第一样。最后再听他要什么。
06|两位客人的餐点|蛋挞/三明治/果汁/酸奶|给爸爸的/给阿姨的|Some juice for my aunt. A sandwich for my dad.|12|A tart for my dad. Some yogurt for my aunt.|03|for 后面的人才是收到食物的人。两句里顺序可能会换。
07|学校里做什么|读书/写字/画画/唱歌|在学校做的第一件事/在学校做的第二件事|We sing at school. We draw at school.|32|We read at school. We write at school.|01|留意 we 后面的动作。at school 告诉我们地点。
07|不同的爱好|画画/唱歌/读书/写字|我喜欢/我的朋友喜欢|My friend likes to draw. I like to sing.|10|I like to write. My friend likes to read.|32|找出 I 和 my friend 的不同，按谁喜欢什么来配对。
08|听指令做清洁|窗户/门/书桌/椅子|第一处打扫/第二处打扫|Clean the chair, please. Clean the desk, please.|32|Clean the door, please. Clean the window, please.|10|两句都有 clean 和 please，要听清中间的物品。
08|打扫小分队|门/窗户/书桌/椅子|先打扫哪里/再打扫哪里|Clean the desk. Clean the door.|20|Clean the window. Clean the chair.|13|指令中 the 后面的物品不同。听完用手指一指。
09|爸妈的职业|教师/医生/护士/厨师|爸爸是/妈妈是|My mum is a doctor. My dad is a teacher.|01|My dad is a cook. My mum is a nurse.|32|dad 和 mum 后面分别介绍了不同的职业。
09|亲人的工作|农民/工人/厨师/教师|阿姨是/叔叔是|My uncle is a worker. My aunt is a farmer.|01|My aunt is a teacher. My uncle is a cook.|32|aunt 是阿姨，uncle 是叔叔。再听明白每个人的工作。"""

# Prompt, context, two reply slots, oral model. No spelling test.
TALK="""01|相册里的两位亲人|阿姨和叔叔|先介绍阿姨|She's my aunt.|He's my aunt.|She's my uncle.|再介绍叔叔|He's my uncle.|She's my uncle.|He's my dad.|女性用 she，男性用 he，称呼也要对。|拿一张家庭照，先介绍一位女性亲人，再介绍一位男性亲人。|介绍两人，用对称呼和他或她。|She's my aunt. He's my uncle.
01|帮同学认人|男孩是表弟，旁边是爸爸|同学指男孩问 Who's he?|He's my cousin.|She's my cousin.|He's my dad.|再问旁边的男子|He's my dad.|He's my uncle.|She's my aunt.|cousin 可以表示表弟，dad 是爸爸。|请家人指向照片中的一位亲人，问你是谁。你回答，再交换角色。|问句说清是男是女，回答中有亲人的称呼。|Who's he? He's my cousin.
02|介绍我的宠物|我有一只小兔子|告诉同学你养的动物|I have a rabbit.|I have a cat.|I have a dog.|补充说它小|It's small.|It's big.|It's tall.|先说动物名称，再用 small 说大小。|介绍一只你想养的小动物。再告诉家人它是大还是小。|至少说两句，动物和大小说清楚。|I have a cat. It's small.
02|猜猜宠物卡|卡上画了一只大狗|朋友问 What do you have?|I have a dog.|I have a cat.|I have a hamster.|朋友问 Is it small?|No, it's big.|Yes, it's small.|It's a cat.|先辨清动物。问小不小时，大狗要用否定回答。|画一只宠物，不让家人看。说出动物和大小，请家人复述一遍。|说出一只宠物，能再说出它的大小。|I have a dog. It's big.
03|给动物加说明|长颈鹿的脖子很长，尾巴很短的是小熊|介绍长颈鹿的脖子|It has a long neck.|It has long ears.|It has a short neck.|介绍小熊的尾巴|It has a short tail.|It has a long tail.|It has a long neck.|neck 和 tail 是不同部位。long 和 short 意思相反。|指着长颈鹿图，说出名字和一个特征。|名字说清楚，用它有来描述自己的发现。|It's a giraffe. It has a long neck.
03|给小兔子做名片|小兔子耳朵长，尾巴短|写耳朵的特征|It has long ears.|It has short ears.|It has a long tail.|写尾巴的特征|It has a short tail.|It has a long tail.|It has short ears.|ears 表示两只耳朵，a short tail 表示一条短尾巴。|用两个英语句子描述兔子的耳朵和尾巴，请家人猜是哪只动物。|说到两个部位，长短都符合小兔子的样子。|It has long ears. It has a short tail.
04|近处的水果|手边放着一篮苹果|你问近处这些是什么|What are these?|What are those?|What is it?|同伴回答|They're apples.|They're pears.|It's an apple.|these 问身边的多个物品，回答也要表示多个。|指着身边的几个苹果，问家人它们是什么。交换角色再说一次。|能用近处问句，回答水果时表示多个。|What are these? They're apples.
04|远处的物品|远处摆着几个南瓜|问远处那些是什么|What are those?|What are these?|What's this?|同伴回答|They're pumpkins.|They're apples.|It's a pumpkin.|远处的多个物品用 those，多个南瓜用 pumpkins。|把两个水果放远一点，问家人远处那些是什么，再试着回答。|用远处的问法，回答时说清多件物品。|What are those? They're pears.
06|做个小主人|请客人喝果汁，客人愿意喝|主人说|Have some juice, please.|Have a tart, please.|Some yogurt, please.|客人接过时说|Thank you.|No, thank you.|You're welcome.|分清邀请和接受，接受时要道谢。|请家人喝一样饮品。家人接过后道谢。再换角色。|主动邀请，有礼貌地回应。|Have some juice, please. Thank you.
06|换一种点心|你不想吃三明治，想要蛋挞|先婉拒三明治|No, thank you.|Yes, please.|You're welcome.|再要一只蛋挞|A tart, please.|A sandwich, please.|Some juice, please.|先有礼貌地谢绝，再提出想要的点心。|家人递给你一种食物，请礼貌谢绝并提出另一种选择。|先谢绝，后提出要求，两次都很有礼貌。|No, thank you. A tart, please.
07|学校里的两件事|上午读书，下午唱歌|说上午的活动|We read.|We write.|We draw.|说下午的活动|We sing.|We read.|We play games.|先想动作，read 是读书，sing 是唱歌。|向家人说两件你在学校做的事，配上动作。|说出两个不同的校园活动。|We read at school. We draw at school.
07|邀请伙伴|你想和大家一起画画，小伙伴同意了|你这样提议|Let's draw.|Let's write.|Let's sing.|伙伴这样回应|OK!|No, thank you.|It's a school.|提议用 Let's，draw 是画画。对方已经同意。|请家人和你一起在学校唱歌，再换角色回答。|提议里有动作，另一句表示同意。|Let's sing. OK!
08|分配打扫任务|请同伴擦窗，再擦门|第一句|Clean the window, please.|Clean the door, please.|Clean the chair, please.|第二句|Clean the door, please.|Clean the desk, please.|Clean the window, please.|window 是窗户，door 是门，留意顺序。|和家人轮流发出两条整理物品的指令，用动作回应。|两件物品不相同，动作和口令一致。|Clean the desk, please. Clean the chair, please.
08|整理课桌|你请同伴擦课桌，同伴做好后你向他道谢|先提请求|Clean the desk, please.|Clean the window, please.|Clean the door, please.|做完后说|Thank you.|No, thank you.|Clean it, please.|第一句点名 desk，第二句表示感谢。|请家人擦一把椅子。家人做完后，记得再说一句话。|请求里有礼貌用语，最后表达感谢。|Clean the chair, please. Thank you.
09|介绍爸爸妈妈|爸爸是厨师，妈妈是医生|先介绍爸爸|He's a cook.|He's a doctor.|She's a cook.|再介绍妈妈|She's a doctor.|He's a doctor.|She's a nurse.|注意他和她，也要注意两个人的职业。|假装爸爸是一位医生，妈妈是一位老师。分别介绍他们。|每句话都有人物和工作。|My dad is a doctor. My mum is a teacher.
09|化装舞会|女孩扮护士，男孩扮老师|回答女孩的职业|She's a nurse.|He's a nurse.|She's a teacher.|回答男孩的职业|He's a teacher.|He's a doctor.|She's a teacher.|nurse 是护士，teacher 是老师。人称要与扮演者对应。|扮演一名小厨师，再邀请家人扮演另一种职业。向同伴介绍自己和家人。|能介绍自己的工作，也能说出另一位的工作。|I'm a cook. She's a nurse."""

def build():
    result={}
    def push(n,q):result.setdefault('ea'+n+'01',[]).append(q)
    for row in SCENES.splitlines():
        n,*entries=row.split('|')
        terms=[v.split(':') for v in entries]
        for order in [(1,3,0),(2,0,1),(3,1,0,2),(0,2,3,1)]:
            seq=[terms[j] for j in order]
            script='. '.join(v[2] for v in seq)+'.'
            names=[v[0] for v in seq]
            push(n,dict(kind='order',track='sequence',challenge=len(seq)>3,skill='听音排图',
                  prompt=f'按听到的顺序，点出这{len(seq)}张图。',audio=[clip(script)],listen=True,
                  pictures=dict(sorted((v[0],v[1]) for v in seq)),answer=' → '.join(names),options=names,
                  hints=['先听第一张和最后一张，中间的再听一次。','先找出第一张图。再听一遍，听到一个词就指一张图。'],
                  why=script+'　顺序是'+'、'.join(names)+'。再听一遍，边指边说。'))
    for row in CLUES.splitlines():
        n,skill,vocab,labels,line1,k1,line2,k2,why=row.split('|')
        pool=vocab.split('/')
        for text,keys in ((line1,k1),(line2,k2)):
            values=[pool[int(i)] for i in keys]
            fields=[choice(label,value,*[x for x in pool if x!=value]) for label,value in zip(labels.split('/'),values)]
            push(n,parts('listen',skill,'听完这段话，给两处都选好答案。',fields,
                '先看两处分别问什么，按需要的信息听。',why,
                text+'　'+why+' 依次选'+'、'.join(values)+'。',listen=True,audio=[clip(text)]))
    for row in TALK.splitlines():
        n,title,scene,l1,a,b,c,l2,d,e,f,why,task,rubric,model=row.split('|')
        push(n,parts('dialog','情境问答',title+'。选好两句合适的话。',[choice(l1,a,b,c),choice(l2,d,e,f)],
             '先说清谁在说话，想想当时发生了什么。',why,why+'　'+a+' '+d,body=scene+'。',
             spokenPrompt='看看这个场景，给两处各选一句合适的英文。'))
        push(n,oral('开口对话',title+'。和家人演一演。',task,rubric,model,
                    spokenPrompt='看看屏幕上的任务，先自己说。说完可以对照例句，和家人再试一次。'))
    return result

