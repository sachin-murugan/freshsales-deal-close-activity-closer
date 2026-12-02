from PIL import Image, ImageDraw, ImageFont, ImageFilter
import sys
T='/root/.claude/projects/-home-user/a93df4ac-07a8-5bd8-8ae6-e3cbbac927ec/tool-results/mcp-claude-in-chrome-blob-'
FB='/usr/share/fonts/opentype/inter/Inter-Bold.otf'; FR='/usr/share/fonts/opentype/inter/Inter-Regular.otf'
shots=[
 ('1796218153930-dro0r4','1-before.png','Before: the deal is still open','Two upcoming tasks, a meeting and a site visit are waiting on "Acme Corp - Annual plan".',[(444,409,1114,482)]),
 ('1796218190636-r60kl9','2-won-note.png','Mark the deal Won and the app does the rest','A note on the deal lists exactly what was completed, stamped with the close time.',[(1029,282,1337,382),(1135,578,1332,602)]),
 ('1796218196060-ze9mlz','3-tasks.png','Open tasks are completed at the close time','Both tasks now show Completed, with the moment the deal was won.',[(954,365,1114,438),(744,565,904,675)]),
 ('1796218209031-wv5s13','4-meetings.png','Meetings are completed too','The kickoff meeting is closed off instead of sitting in the calendar as overdue.',[(954,242,1114,315),(744,442,904,492)]),
 ('1796218217545-grajcm','5-sales-activity.png','So is every sales activity type, custom ones included','A custom "In Person Visit" activity, completed automatically.',[(954,180,1114,253),(744,346,904,396)]),
]
W,H=1600,1000
for src,out,title,sub,boxes in shots:
    im=Image.open(T+src+'.jpg').convert('RGB')
    d=ImageDraw.Draw(im)
    # mask profile avatar
    d.rectangle((1328,12,1364,48),fill=(30,48,70))
    for b in boxes:
        for k in range(4):
            d.rounded_rectangle((b[0]-6-k,b[1]-6-k,b[2]+6+k,b[3]+6+k),radius=10,outline=(255,140,0))
    bg=Image.new('RGB',(W,H),(14,45,78))
    g=ImageDraw.Draw(bg)
    for y in range(H):
        t=y/H; g.line((0,y,W,y),fill=(int(14+10*t),int(45+60*t),int(78+50*t)))
    g.text((70,38),title,font=ImageFont.truetype(FB,44),fill='white')
    g.text((70,96),sub,font=ImageFont.truetype(FR,26),fill=(200,222,240))
    s=min(1460/im.width,(H-170)/im.height)
    im=im.resize((int(im.width*s),int(im.height*s)),Image.LANCZOS)
    x=(W-im.width)//2; y=150
    sh=Image.new('L',(W,H),0); ImageDraw.Draw(sh).rounded_rectangle((x+6,y+10,x+im.width+6,y+im.height+10),14,fill=140)
    bg.paste((0,0,0),(0,0),sh.filter(ImageFilter.GaussianBlur(14)))
    m=Image.new('L',im.size,0); ImageDraw.Draw(m).rounded_rectangle((0,0,im.width,im.height),12,fill=255)
    bg.paste(im,(x,y),m)
    bg.save('shots/'+out)
print('ok')
