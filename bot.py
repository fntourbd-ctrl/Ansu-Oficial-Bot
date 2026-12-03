
import os, time, json, requests, secrets
from urllib.parse import quote

TOKEN=os.environ["BOT_TOKEN"]
OWNER="lnsupportteam"
DB=os.environ.get("FIREBASE_DATABASE_URL","https://ansu-oficial-bot-default-rtdb.firebaseio.com").rstrip("/")
API=f"https://api.telegram.org/bot{TOKEN}/"
offset=0

def fb(path="", data=None, method=None):
    url=DB+"/"+path.strip("/")+".json"
    r=requests.request(method or ("PUT" if data is not None else "GET"),url,json=data,timeout=25)
    r.raise_for_status()
    return r.json()

def call(method, data=None, files=None):
    r=requests.post(API+method,data=data,files=files,timeout=90)
    r.raise_for_status()
    return r.json()

def send(chat,text,markup=None):
    d={"chat_id":chat,"text":text}
    if markup: d["reply_markup"]=json.dumps(markup)
    call("sendMessage",d)

def is_owner(user):
    return (user.get("username") or "").lower()==OWNER.lower()

def main_menu():
    return {"inline_keyboard":[
      [{"text":"➕ Add Button","callback_data":"admin:add"}],
      [{"text":"📋 Manage Buttons","callback_data":"admin:list"}],
      [{"text":"📢 Broadcast","callback_data":"admin:broadcast"}],
      [{"text":"👥 Users","callback_data":"admin:users"}]
    ]}

def user_keyboard():
    buttons=fb("buttons") or {}
    rows=[]
    for k,b in buttons.items():
        title=b.get("title","Button")
        typ=b.get("type","url")
        if typ=="url": btn={"text":title,"url":b.get("url","https://example.com")}
        else: btn={"text":title,"callback_data":"item:"+k}
        rows.append([btn])
    return {"inline_keyboard":rows}

def add_prompt(chat):
    send(chat,"নতুন Button-এর তথ্য এভাবে পাঠাও:\nTITLE | TYPE | VALUE\n\nTYPE: url / text\nউদাহরণ:\nDownload | url | https://example.com\nNotice | text | Welcome!")

def handle_message(m):
    chat=m["chat"]["id"]; user=m["from"]; uid=str(user["id"]); txt=m.get("text","")
    if txt.startswith("/start"):
        try:
            old=fb("users/"+uid) or {}
            fb("users/"+uid,{"id":int(uid),"username":user.get("username",""),"first_name":user.get("first_name",""),"blocked":old.get("blocked",False)})
        except Exception as e: print("Firebase user write:",e)
        if is_owner(user):
            send(chat,"👑 Owner Admin Panel",main_menu())
        else:
            try: send(chat,"Welcome! নিচের Button থেকে নির্বাচন করুন।",user_keyboard())
            except Exception: send(chat,"Welcome!")
        return
    if is_owner(user) and txt.startswith("/admin"):
        send(chat,"👑 Admin Panel",main_menu()); return
    if is_owner(user) and "|" in txt:
        try:
            title,typ,value=[x.strip() for x in txt.split("|",2)]
            if typ not in ("url","text"): raise ValueError("type must be url or text")
            data=fb("buttons") or {}; key=secrets.token_hex(5)
            item={"title":title,"type":typ}
            item["url" if typ=="url" else "content"]=value
            data[key]=item; fb("buttons",data)
            send(chat,"✅ Button যোগ হয়েছে।",main_menu())
        except Exception as e: send(chat,"Save failed: "+str(e))
        return

def handle_callback(q):
    user=q["from"]; chat=q["message"]["chat"]["id"]; data=q["data"]
    call("answerCallbackQuery",{"callback_query_id":q["id"]})
    if data.startswith("item:"):
        key=data.split(":",1)[1]; item=(fb("buttons/"+key) or {})
        if item.get("type")=="text": send(chat,item.get("content",""))
        return
    if not is_owner(user):
        send(chat,"⛔ Access denied"); return
    if data=="admin:add": add_prompt(chat)
    elif data=="admin:list":
        buttons=fb("buttons") or {}
        if not buttons: send(chat,"এখনো কোনো Button নেই।",main_menu()); return
        rows=[]
        for k,b in buttons.items():
            rows.append([{"text":"🗑 "+b.get("title","Button"),"callback_data":"del:"+k}])
        rows.append([{"text":"⬅️ Back","callback_data":"admin:home"}])
        send(chat,"Button Delete করতে নিচে চাপ দাও:",{"inline_keyboard":rows})
    elif data.startswith("del:"):
        key=data.split(":",1)[1]; buttons=fb("buttons") or {}; buttons.pop(key,None); fb("buttons",buttons)
        send(chat,"Deleted.",main_menu())
    elif data=="admin:home": send(chat,"👑 Owner Admin Panel",main_menu())
    elif data=="admin:users":
        users=fb("users") or {}; send(chat,f"মোট User: {len(users)}",main_menu())
    elif data=="admin:broadcast":
        send(chat,"Broadcast পাঠাতে এই ফরম্যাটে মেসেজ দাও:\n/broadcast তোমার মেসেজ")
    if data=="admin:home": return

def main():
    global offset
    while True:
        try:
            res=call("getUpdates",{"offset":offset,"timeout":25})
            for u in res.get("result",[]):
                offset=u["update_id"]+1
                if "message" in u: handle_message(u["message"])
                elif "callback_query" in u: handle_callback(u["callback_query"])
        except Exception as e:
            print("Polling error:",e); time.sleep(5)

if __name__=="__main__": main()
