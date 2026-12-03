import os, time, json, secrets, requests

TOKEN=os.environ["BOT_TOKEN"]
OWNER="lnsupportteam"
DB=os.environ.get("FIREBASE_DATABASE_URL","https://ansu-oficial-bot-default-rtdb.firebaseio.com").rstrip("/")
API=f"https://api.telegram.org/bot{TOKEN}/"
offset=0
PENDING={}

def fb(path="", value=None, write=False):
    url=DB+"/"+path.strip("/")+".json"
    r=requests.put(url,json=value,timeout=25) if write else requests.get(url,timeout=25)
    r.raise_for_status()
    return r.json()

def tg(method,data=None):
    r=requests.post(API+method,data=data,timeout=90)
    r.raise_for_status()
    out=r.json()
    if not out.get("ok"): print("Telegram API:",out)
    return out

def is_owner(user):
    return (user.get("username") or "").lower()==OWNER

def send(chat,text,keyboard=None):
    d={"chat_id":chat,"text":text}
    if keyboard: d["reply_markup"]=json.dumps(keyboard)
    return tg("sendMessage",d)

def owner_panel():
    return {"inline_keyboard":[
      [{"text":"➕ Add New Button","callback_data":"adm:add"}],
      [{"text":"🗂 Manage Buttons","callback_data":"adm:list"},{"text":"📢 Broadcast","callback_data":"adm:broadcast"}],
      [{"text":"🔒 Join Channel","callback_data":"adm:channel"},{"text":"👥 User Count","callback_data":"adm:users"}]
    ]}

def get_channel(): return fb("settings/force_join_channel")

def is_joined(uid):
    channel=get_channel()
    if not channel: return True
    try:
        r=tg("getChatMember",{"chat_id":channel,"user_id":uid})
        return r.get("result",{}).get("status") in ("creator","administrator","member")
    except Exception as e:
        print("Join check:",e); return False

def join_prompt(chat):
    channel=get_channel()
    if not channel:
        send(chat,"⚠️ Admin এখনো Join Channel সেট করেনি।"); return
    rows=[]
    if str(channel).startswith("@"):
        rows.append([{"text":"📢 JOIN CHANNEL","url":"https://t.me/"+channel[1:]}])
    rows.append([{"text":"✅ I'VE JOINED — CHECK","callback_data":"verify_join"}])
    send(chat,"🔒 Bot ব্যবহার করতে আগে Channel-এ Join করুন। Join করে নিচের Check বাটনে চাপ দিন।",{"inline_keyboard":rows})

def user_menu():
    buttons=fb("buttons") or {}; rows=[]; pair=[]
    for key,b in buttons.items():
        btn={"text":b.get("title","Button"),"url":b.get("url","https://example.com")} if b.get("type")=="url" else {"text":b.get("title","Button"),"callback_data":"item:"+key}
        if b.get("wide"):
            if pair: rows.append(pair); pair=[]
            rows.append([btn])
        else:
            pair.append(btn)
            if len(pair)==2: rows.append(pair); pair=[]
    if pair: rows.append(pair)
    return {"inline_keyboard":rows} if rows else None

def save_user(user):
    uid=str(user["id"]); old=fb("users/"+uid) or {}
    fb("users/"+uid,{"id":user["id"],"username":user.get("username",""),"first_name":user.get("first_name",""),"blocked":old.get("blocked",False)},True)

def start_add(chat,uid):
    PENDING[uid]={"step":"type"}
    send(chat,"কী ধরনের Button তৈরি করবে?",{"inline_keyboard":[
      [{"text":"🔗 Link Button","callback_data":"type:url"},{"text":"💬 Text Button","callback_data":"type:text"}],
      [{"text":"❌ Cancel","callback_data":"adm:home"}]
    ]})

def handle_message(m):
    chat=m["chat"]["id"]; user=m["from"]; uid=user["id"]; text=m.get("text","").strip()
    try: save_user(user)
    except Exception as e: print("Save user:",e)

    if text.startswith("/start"):
        if is_owner(user):
            send(chat,"👑 Welcome Owner! নিচের Button দিয়ে সব Control করো।",owner_panel())
        elif is_joined(uid):
            send(chat,"স্বাগতম! নিচের Menu থেকে নির্বাচন করুন।",user_menu())
        else: join_prompt(chat)
        return

    if not is_owner(user): return
    pending=PENDING.get(uid)
    if not pending: return

    step=pending.get("step")
    if step=="channel":
        channel=text
        if channel.startswith("https://t.me/"): channel="@"+channel.rstrip("/").split("/")[-1]
        elif not channel.startswith("@"): channel="@"+channel
        fb("settings/force_join_channel",channel,True)
        PENDING.pop(uid,None)
        send(chat,"✅ Join Channel সেট হয়েছে: "+channel+"\nBot-কে ওই Channel-এর Admin করে দাও।",owner_panel())
    elif step=="title":
        pending["title"]=text
        if pending["type"]=="url":
            pending["step"]="url"; send(chat,"এবার Button-এর Link পাঠাও:")
        else:
            pending["step"]="content"; send(chat,"এবার Button চাপলে যে Message দেখাবে সেটি পাঠাও:")
    elif step=="url":
        data=fb("buttons") or {}; key=secrets.token_hex(5)
        data[key]={"title":pending["title"],"type":"url","url":text}
        fb("buttons",data,True); PENDING.pop(uid,None)
        send(chat,"✅ Link Button তৈরি হয়েছে!",owner_panel())
    elif step=="content":
        data=fb("buttons") or {}; key=secrets.token_hex(5)
        data[key]={"title":pending["title"],"type":"text","content":text}
        fb("buttons",data,True); PENDING.pop(uid,None)
        send(chat,"✅ Text Button তৈরি হয়েছে!",owner_panel())
    elif step=="broadcast":
        users=fb("users") or {}; sent=failed=0
        for target,u in users.items():
            if u.get("blocked"): continue
            try: tg("sendMessage",{"chat_id":int(target),"text":text}); sent+=1
            except Exception as e: failed+=1; print("Broadcast error",target,e)
            time.sleep(0.04)
        PENDING.pop(uid,None)
        send(chat,f"📢 Broadcast Complete!\n✅ Sent: {sent}\n⚠️ Failed: {failed}",owner_panel())

def handle_callback(q):
    user=q["from"]; chat=q["message"]["chat"]["id"]; data=q["data"]; uid=user["id"]
    tg("answerCallbackQuery",{"callback_query_id":q["id"]})

    if data=="verify_join":
        if is_joined(uid):
            send(chat,"✅ Join Verified!\n\nWelcome to the Bot.",user_menu())
        else: join_prompt(chat)
        return
    if data.startswith("item:"):
        if not is_joined(uid): join_prompt(chat); return
        item=(fb("buttons/"+data.split(":",1)[1]) or {})
        if item.get("type")=="text": send(chat,item.get("content",""))
        return

    if not is_owner(user):
        send(chat,"⛔ Access denied"); return

    if data=="adm:home":
        PENDING.pop(uid,None); send(chat,"👑 Owner Admin Panel",owner_panel())
    elif data=="adm:add": start_add(chat,uid)
    elif data.startswith("type:"):
        typ=data.split(":",1)[1]
        PENDING[uid]={"step":"title","type":typ}
        send(chat,"Button-এর নাম লিখে পাঠাও:")
    elif data=="adm:channel":
        PENDING[uid]={"step":"channel"}
        send(chat,"শুধু Channel-এর নাম পাঠাও। যেমন: @mychannel")
    elif data=="adm:broadcast":
        PENDING[uid]={"step":"broadcast"}
        send(chat,"📢 Broadcast Message লিখে পাঠাও। Cancel করতে Admin Panel চাপো।")
    elif data=="adm:users":
        users=fb("users") or {}; send(chat,f"👥 মোট User: {len(users)}",owner_panel())
    elif data=="adm:list":
        buttons=fb("buttons") or {}
        rows=[[{"text":"🗑 "+v.get("title","Button"),"callback_data":"del:"+k}] for k,v in buttons.items()]
        rows.append([{"text":"⬅️ Back","callback_data":"adm:home"}])
        send(chat,"যে Button Delete করতে চাও সেটি নির্বাচন করো:",{"inline_keyboard":rows})
    elif data.startswith("del:"):
        key=data.split(":",1)[1]; buttons=fb("buttons") or {}; buttons.pop(key,None); fb("buttons",buttons,True)
        send(chat,"🗑 Button Delete হয়েছে।",owner_panel())

def main():
    global offset
    print("Bot started; owner:",OWNER)
    while True:
        try:
            res=tg("getUpdates",{"offset":offset,"timeout":25})
            for update in res.get("result",[]):
                offset=update["update_id"]+1
                if "message" in update: handle_message(update["message"])
                elif "callback_query" in update: handle_callback(update["callback_query"])
        except Exception as e:
            print("Polling error:",e); time.sleep(5)

if __name__=="__main__": main()
