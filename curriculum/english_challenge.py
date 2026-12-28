"""Two-clue listening supported by oral sentence reconstruction."""
from .core import quiz, clip

# Unit | target | three to five tiles in speaking order | speech | listening task |
# three choices | two-part evidence. Two probes of each skill share a knowledge point.
DATA = """ea01|她是我的姑姑|She/is/my/aunt|My aunt is tall. My uncle is short.|说话人怎样介绍两位亲人？|姑姑高，叔叔矮|姑姑矮，叔叔高|两位都高|aunt 是姑姑，后面是 tall。uncle 后面是 short。
ea01|他是我的表哥|He/is/my/cousin|This is my cousin. He is tall.|介绍的是谁？他长得怎样？|个子高的男性表亲|个子高的叔叔|个子矮的女性表亲|cousin 是表亲。He 提示是男生，tall 说明个子高。
ea02|我有一只大狗|I/have/a/big/dog|My dog is big. My cat is small.|两只动物的大小怎样？|狗大，猫小|猫大，狗小|猫和狗都小|先把 dog 和 big 连起来，再把 cat 和 small 连起来。
ea02|我的兔子很小|My/rabbit/is/small|I have a rabbit. It has long ears.|说话人介绍了哪只动物？|长耳朵的兔子|短耳朵的兔子|长耳朵的狗|第一句的 rabbit 是兔子。后一句的 It 指这只兔子，long ears 是长耳朵。
ea03|它有一条短尾巴|It/has/a/short/tail|My monkey has a long tail. My bear has a short tail.|谁的尾巴长，谁的尾巴短？|猴子长，小熊短|小熊长，猴子短|猴子和小熊都长|monkey 和 long 一起出现，bear 和 short 一起出现。
ea03|长颈鹿有长脖子|The/giraffe/has/a long/neck|The giraffe has a long neck. The rabbit has long ears.|哪个特征说对了？|长颈鹿脖子长，兔子耳朵长|长颈鹿耳朵长，兔子脖子长|两只动物只说了尾巴|neck 指脖子，ears 指耳朵。两次 long 修饰的部位不同。
ea04|这些是苹果|These/are/apples|These are apples. Those are pears.|小朋友站在果摊前。近处和远处各有什么？|近处苹果，远处梨|近处梨，远处苹果|近处苹果，远处南瓜|These 指近处，后面是 apples。Those 指远处，后面是 pears。
ea04|那些是南瓜|Those/are/pumpkins|Those are apples. These are pumpkins.|要先拿身边的，再去拿远处的。按什么顺序？|先拿南瓜，再拿苹果|先拿苹果，再拿南瓜|先拿南瓜，再拿梨|先听到的是远处的苹果。要求先去近处，所以要先拿 these 后面的 pumpkins。
ea05|我的兔子有长耳朵|My/rabbit/has/long/ears|I have a rabbit and a dog. My dog is big.|哪张动物卡一定符合录音？|有一只大狗和一只兔子|有一只小狗和一只兔子|有一只大狗和一只猫|第一句有 rabbit 和 dog。第二句只说狗大。
ea05|看看那只大老虎|Look/at/the/big/tiger|Look at my cat. It has a long tail.|哪张图能贴在这一页？|长尾巴的猫|短尾巴的猫|长尾巴的猴子|cat 确定动物，long tail 确定尾巴长。
ea06|请喝些果汁，礼貌用语放最后|Have/some/juice/please|Have some juice. No, thank you. A sandwich, please.|客人最后想要什么？|要三明治，没接受果汁|要果汁，没要三明治|果汁和三明治都要|No, thank you. 婉拒了果汁，最后一句才是客人的选择。
ea06|我喜欢蛋挞|I/like/tarts|A tart for you. Thank you. Some juice, please.|小客人怎样回应？|收下蛋挞，还要果汁|不要蛋挞，只要果汁|收下蛋挞，不要果汁|先说 Thank you. 表示接受，后面又要了 juice。
ea07|我们在学校读书，地点放最后|We/read/at/school|We read at school. We sing at home.|放学回家后，录音里说做什么？|在家唱歌，在校读书|在家读书，在校唱歌|在家读书又唱歌|read 配 at school，sing 配 at home。不要只听动作。
ea07|我们一起唱歌|We/sing/together|We sing together. We write at school.|第二句说在学校做什么？|写字|唱歌|读书|第二句的 write 是写字，第一句说一起唱歌。
ea08|请擦书桌，礼貌用语放最后|Clean/the/desk/please|Clean the desk, please. Then clean the door.|按录音，先清洁哪里，再清洁哪里？|先书桌后门|先门后书桌|先书桌后窗|先听到 desk。Then 表示接下来，后面是 door。
ea08|我们一起清洁椅子吧|Let's/clean/the/chairs|Let's clean the chairs. Don't clean the window.|该做和暂时不要做的各是什么？|擦椅子，不擦窗|擦窗，不擦椅子|两样都擦|第一句邀请一起擦椅子，第二句的 Don't 表示不要。
ea09|我的爸爸是医生|My/dad/is/a/doctor|My dad is a cook. My aunt is a doctor.|听完两句话，怎样配对？|爸爸是厨师，姑姑是医生|爸爸是医生，姑姑是厨师|爸爸是厨师，姑姑是老师|dad 后面是 cook，aunt 后面是 doctor。
ea09|她是一名老师|She/is/a/teacher|My uncle is a teacher. My dad is a doctor.|谁教书，谁看病？|叔叔教书，爸爸看病|爸爸教书，叔叔看病|两人都教书|teacher 是老师，doctor 是医生。先后说的是叔叔、爸爸。
ea10|我是一名厨师|I/am/a/cook|I'm a cook. He's a doctor.|化装舞会上，我和他分别扮演谁？|我扮厨师，他扮医生|我扮医生，他扮厨师|我扮老师，他扮医生|I'm 介绍自己，He's 介绍他。cook 是厨师。
ea10|他是一名医生|He/is/a/doctor|She's a teacher. I'm a doctor.|找出我的角色和她的角色。|我扮医生，她扮老师|我扮老师，她扮医生|我扮厨师，她扮老师|先说的是她，后说的是我。注意题目先问谁。
ea11|这是一只熊|This/is/a/bear|Look at the bear. It has a short tail.|词典该贴哪一组图？|熊和短尾巴|熊和长尾巴|猴子和短尾巴|bear 表示熊，short 和 tail 要一起听。
ea11|这是一个橙子|This/is/an/orange|I see an apple and an orange. The apple is big.|听清是哪一个大。|苹果大，也有橙子|橙子大，也有苹果|苹果大，也有梨|两种水果是苹果和橙子。第二句单独说 apple 大。
ea12|我看见一个梨|I/see/a/pear|This is a pear. That is a desk.|先说的和后说的各属于哪一类？|先水果，后家具|先家具，后水果|两样都是水果|pear 是梨，desk 是书桌。按听到的次序分类。
ea12|这是我的书桌|This/is/my/desk|My dog is small. My uncle is tall.|学过的词里，哪两个在形容样子？|小和高|小和矮|大和高|small 形容狗小，tall 形容叔叔高。
eb01|我的猫在沙发上|My/cat/is/on/the sofa|The cat is on the sofa. The ball is in the basket.|猫和球分别在哪里？|猫在沙发上，球在篮子里|猫在篮子里，球在沙发上|猫在沙发下，球在篮子里|on 是在上面，in 是在里面。注意各自对应的物品。
eb01|看看篮子里面|Look/in/the/basket|My cat is in the basket. My hat is on the sofa.|拿帽子去找猫，应该从哪里走到哪里？|从沙发走到篮子旁|从篮子走到沙发旁|从桌边走到篮子旁|先定位 hat 在沙发上，再去 cat 所在的篮子旁。
eb02|我喜欢吃鱼|I/like/fish|Some rice for you. Fish for me.|两份食物该怎样分？|你吃米饭，我吃鱼|你吃鱼，我吃米饭|你吃鱼，我吃蔬菜|for you 表示给你，for me 表示给我。
eb02|给你一些米饭|Some/rice/for/you|Fish for you. Some rice for me.|要把说话人的那份端过去，选哪份？|米饭|鱼|西兰花|说话人说 me，找 for me 前面的食物。
eb03|我喜欢体育课|I/like/PE|I like PE. My friend likes Maths.|哪种说法符合录音？|我喜欢体育，朋友喜欢数学|我喜欢数学，朋友喜欢体育|我和朋友都喜欢数学|先听 I，再听 my friend。PE 是体育，Maths 是数学。
eb03|我们今天有语文课，时间放最后|We/have/Chinese/today|We have Chinese today. I like English.|哪门是今天有的课，哪门是喜欢的课？|今天有语文，喜欢英语|今天有英语，喜欢语文|今天有数学，喜欢英语|have 说今天有什么课，like 表示喜欢。
eb04|我有一双眼睛|I/have/two/eyes|I have big eyes and a small mouth.|怎样画这张脸？|大眼睛，小嘴巴|小眼睛，大嘴巴|大眼睛，大嘴巴|big 跟 eyes 放一起，small 跟 mouth 放一起。
eb04|看我的鼻子|Look/at/my/nose|My nose is small. My eyes are big.|第二句说哪个部位大？|眼睛|鼻子|嘴巴|第一句说鼻子小，第二句的 eyes 才是眼睛。
eb05|她有长头发|She/has/long/hair|My friend has long hair. I have short hair.|合照里怎样找到我们？|朋友长发，我短发|朋友短发，我长发|两人都长发|my friend 和 long hair 相配，I 和 short hair 相配。
eb05|我们俩都喜欢数学|We/both/like/Maths|We both like Maths. I like PE too.|哪门课可以确定两个人都喜欢？|数学|体育|语文|both 表示两人都，第二句只说自己。
eb06|你会滑冰吗|Can/you/skate|I can skate. I can't swim.|我会什么，还不会什么？|会滑冰，不会游泳|会游泳，不会滑冰|滑冰和游泳都会|比较 can 和 can't，后一句否定游泳。
eb06|我会骑自行车|I/can/ride/a/bike|Can you skip? Yes, I can. Can you skate? No, I can't.|哪一项回答了会？|跳绳|滑冰|游泳|Yes 跟在 skip 后，No 跟在 skate 后。
eb07|我喜欢这条连衣裙|I/like/this/dress|I like this dress. My friend likes that skirt.|两人选了同一种衣服吗？|不同，我选连衣裙，朋友选半身裙|不同，我选半身裙，朋友选连衣裙|相同，都选半身裙|dress 指连衣裙，skirt 指半身裙。
eb07|这条短裤是蓝色的|These/shorts/are/blue|The shorts are blue. The hat is green.|店员应该拿哪一套？|蓝短裤和绿帽子|绿短裤和蓝帽子|蓝短裤和蓝帽子|先听 shorts，再听 hat，各有自己的颜色。
eb08|我喜欢夏天|I/like/summer|It's summer. We play on the beach.|时间和地点怎样配对？|夏天在沙滩|秋天在沙滩|夏天在泳池|summer 说明季节，beach 说明地点。
eb08|我们在沙滩上玩，地点放最后|We/play/on/the beach|I like ice cream. My friend likes orange juice.|带两份东西去沙滩，怎么分？|我吃冰激凌，朋友喝橙汁|我喝橙汁，朋友吃冰激凌|两人都喝橙汁|ice cream 和 orange juice 是两种不同的东西。分别听谁说喜欢什么。
eb09|请排队，礼貌用语放句首|Please/queue/up|Please queue up. Don't push.|听到两条要求，应该怎样做？|排好队，不推人|排队时可以往前挤|可以不排队，只要不推人|第一句要排队，第二句说不能推挤，两条都要做到。
eb09|请不要大喊，礼貌用语放句尾|Don't/shout/please|Don't shout. Let's talk here.|哪种做法最合适？|在这里轻声说话|在这里大声喊|这里一句话都不能说|shout 是大喊，talk 是交谈。不要大声喊，仍可以交谈。
eb10|我的帽子在这里，用这里开头|Here/is/my/hat|I have a hat. My friend has a ball.|夏令营要认领物品。哪份对？|我拿帽子，朋友拿球|我拿球，朋友拿帽子|我和朋友都拿球|前一句的 I 是我，后一句的 my friend 是朋友。
eb10|你能和我一起跳绳吗|Can/you/skip/with/me|I can swim. Can you skip with me?|我先说了自己的本领，后来邀请你做什么？|一起跳绳|一起游泳|一起滑冰|第一句说 swim，第二句用 Can you 邀请对方 skip。
eb11|这是一个泳池|This/is/a/pool|Here is a dress. Here is a hat.|这两样物品属于哪一类？|都是穿戴的东西|都是食物|都是学习用品|dress 是连衣裙，hat 是帽子，都是能穿戴的物品。
eb11|让我们一起滑冰吧|Let/us/skate|Let's skate. Then let's swim.|先做什么，再做什么？|先滑冰再游泳|先游泳再滑冰|先跳绳再滑冰|Then 后面是接下来的活动。skate 是滑冰，swim 是游泳。
eb12|这个篮子很大|The/basket/is/big|The basket is big. The ball is small.|先说小的物品，再说大的物品，顺序怎样？|球、篮子|篮子、球|球、沙发|题目要求先小后大，和听到的次序不同。
eb12|我喜欢西兰花|I/like/broccoli|I like broccoli. My friend likes fish.|想给两人各画一种喜欢的食物，怎么画？|我配蔬菜，朋友配鱼|我配鱼，朋友配蔬菜|两人都配蔬菜|broccoli 是西兰花，第一句说自己。fish 在第二句，是朋友喜欢的。"""

def build():
    result={}
    for line in DATA.splitlines():
        unit,meaning,tiles,speech,question,a,b,c,why=line.split('|')
        code=unit+'01'
        options=tiles.split('/')
        sentence=' '.join(options)+('?' if options[0]=='Can' else '.')
        # Punctuation is restored in the explanation, not printed on tiles as a clue.
        sound=clip(speech,lang='en')
        listening=quiz('听懂关键信息',question,a,[b,c],
            '按问题找两处信息。想想先后顺序，有没有说谁、在哪里或做什么。',
            why.split('。')[0]+'。再听一次，把条件都对上。',
            speech+'　'+why,listen=True,audio=[sound])
        sentence=sentence.replace(' please.',', please.')
        order=dict(kind='order',skill='连词成句',prompt='按意思排成英文句子。',body=meaning+'。',
            answer=' → '.join(options),options=options,
            hints=['先试着说完整句，再找哪一块放在开头。','开头是 '+options[0]+'。想好接下来该说谁或做什么。'],
            why=sentence+'　排好后读一遍。'+meaning+'。')
        result.setdefault(code,[]).extend([listening,order])
    return result

