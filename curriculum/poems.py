"""Public-domain poems, with separately reviewed spoken readings. No textbook facsimiles."""
from .core import readalong,clip
POEMS={
'ca0401':('唐 · 王之涣',[
 ('白日依山尽，','bái rì yī shān jìn'),('黄河入海流。','huáng hé rù hǎi liú'),
 ('欲穷千里目，','yù qióng qiān lǐ mù'),('更上一层楼。','gèng shàng yì céng lóu')],
 '想象太阳落下、黄河奔流，再把最后两句读得更有力量。'),
'ca0402':('唐 · 李白',[
 ('日照香炉生紫烟，','rì zhào xiāng lú shēng zǐ yān'),('遥看瀑布挂前川。','yáo kàn pù bù guà qián chuān'),
 ('飞流直下三千尺，','fēi liú zhí xià sān qiān chǐ'),('疑是银河落九天。','yí shì yín hé luò jiǔ tiān')],
 '想到水从高处直冲下来。“疑是”里可以带一点惊叹。'),
'ca0701':('唐 · 李白',[
 ('危楼高百尺，','wēi lóu gāo bǎi chǐ'),('手可摘星辰。','shǒu kě zhāi xīng chén'),
 ('不敢高声语，','bù gǎn gāo shēng yǔ'),('恐惊天上人。','kǒng jīng tiān shàng rén')],
 '想象已经站在星星旁边，把后两句读得轻一点。'),
'ca0702':('北朝民歌',[
 ('敕勒川，阴山下。','chì lè chuān  yīn shān xià'),('天似穹庐，笼盖四野。','tiān sì qióng lú  lǒng gài sì yě'),
 ('天苍苍，野茫茫。','tiān cāng cāng  yě máng máng'),('风吹草低见牛羊。','fēng chuī cǎo dī xiàn niú yáng')],
 '读出草原的开阔。末句的“见”读 xiàn，在这里是显现的意思。'),
'cb0101':('唐 · 贺知章',[
 ('碧玉妆成一树高，','bì yù zhuāng chéng yí shù gāo'),('万条垂下绿丝绦。','wàn tiáo chuí xià lǜ sī tāo'),
 ('不知细叶谁裁出，','bù zhī xì yè shuí cái chū'),('二月春风似剪刀。','èr yuè chūn fēng sì jiǎn dāo')],
 '前两句想象细长的柳条，后两句读出一问一答的感觉。'),
'cb0102':('清 · 高鼎',[
 ('草长莺飞二月天，','cǎo zhǎng yīng fēi èr yuè tiān'),('拂堤杨柳醉春烟。','fú dī yáng liǔ zuì chūn yān'),
 ('儿童散学归来早，','ér tóng sàn xué guī lái zǎo'),('忙趁东风放纸鸢。','máng chèn dōng fēng fàng zhǐ yuān')],
 '留心“草长”的“长”读 zhǎng。最后一句读出孩子们的欢快。'),
'cb0601':('唐 · 杜甫',[
 ('两个黄鹂鸣翠柳，','liǎng gè huáng lí míng cuì liǔ'),('一行白鹭上青天。','yì háng bái lù shàng qīng tiān'),
 ('窗含西岭千秋雪，','chuāng hán xī lǐng qiān qiū xuě'),('门泊东吴万里船。','mén bó dōng wú wàn lǐ chuán')],
 '读准“一行”的“行”是 háng，“门泊”的“泊”是 bó。眼前的鸟鸣和远方的雪山都在诗里。'),
'cb0602':('宋 · 杨万里',[
 ('毕竟西湖六月中，','bì jìng xī hú liù yuè zhōng'),('风光不与四时同。','fēng guāng bù yǔ sì shí tóng'),
 ('接天莲叶无穷碧，','jiē tiān lián yè wú qióng bì'),('映日荷花别样红。','yìng rì hé huā bié yàng hóng')],
 '想象荷叶一直铺到天边。把后两句里的“碧”和“红”读清楚。')
}
def poem(code,title):
    who,lines,tips=POEMS[code]
    return readalong("古诗诵读","读一读《"+title+"》",[clip(v,py) for v,py in lines],
        tips+"试着合上书背一遍。想不起来时可以点一下，看看这一句。",body=who,poem=True)

def overrides():
    import re
    result={}
    for _,lines,_ in POEMS.values():
        for words,pinyin in lines:
            sounds=iter(pinyin.split())
            for part in re.findall('[一-鿿]+',words):
                result[part]=' '.join(next(sounds) for _ in part)
            assert next(sounds,None) is None
    return result

