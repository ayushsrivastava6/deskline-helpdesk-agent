import React, {useEffect, useRef, useState} from "react";
import {createRoot} from "react-dom/client";
import "./style.css";

type Source = {id:string; title:string; excerpt:string};
type Reply = {answer:string; sources:Source[]; route:string; needs_confirmation:boolean};
type Message = {id:number; role:"user"|"agent"; text:string; sources?:Source[]; confirmation?:string};
type Recognition = {
  lang:string; interimResults:boolean;
  onstart:(()=>void)|null; onend:(()=>void)|null;
  onresult:((event:{results:ArrayLike<ArrayLike<{transcript:string}>>})=>void)|null;
  onerror:((event:{error:string})=>void)|null;
  start:()=>void; stop:()=>void;
};
type SpeechWindow = Window & {SpeechRecognition?:new()=>Recognition; webkitSpeechRecognition?:new()=>Recognition};

const quick = ["How many annual leave days do I get?", "How many leave days does E102 have left?", "How do I reset my password?", "Create an IT ticket for my broken laptop"];
const suggestions = [["HR policies","What is our remote work policy?"],["My leave","How many of my sick leave days are left?"],["IT support","How do I access the VPN?"]];

function App() {
  const [messages,setMessages] = useState<Message[]>([]);
  const [question,setQuestion] = useState("");
  const [busy,setBusy] = useState(false);
  const [speak,setSpeak] = useState(false);
  const [listening,setListening] = useState(false);
  const [notice,setNotice] = useState("Demo data only · Answers may require human review");
  const sequence = useRef(0);
  const locked = useRef(false);
  const recognition = useRef<Recognition|null>(null);
  const bottom = useRef<HTMLDivElement>(null);
  useEffect(()=>{bottom.current?.scrollIntoView({behavior:"smooth"});},[messages,busy]);

  function read(text:string) {
    if ("speechSynthesis" in window) {
      speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang="en-IN";
      speechSynthesis.speak(utterance);
    }
  }
  async function ask(text:string, confirmed=false, voice=false, confirmationId?:number) {
    if (locked.current || !text.trim()) return;
    locked.current=true;
    setBusy(true);
    if(confirmationId !== undefined) setMessages(previous=>previous.map(message=>message.id===confirmationId?{...message,confirmation:undefined}:message));
    if(!confirmed) setMessages(previous=>[...previous,{id:++sequence.current,role:"user",text}]);
    const id=++sequence.current;
    setMessages(previous=>[...previous,{id,role:"agent",text:"Checking the helpdesk…"}]);
    try {
      const response=await fetch("/api/ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question:text,confirmed})});
      if(!response.ok) throw new Error("The helpdesk is currently unavailable. Please try again.");
      const reply:Reply=await response.json();
      setMessages(previous=>previous.map(message=>message.id===id?{...message,text:reply.answer,sources:reply.sources,confirmation:reply.needs_confirmation?text:undefined}:message));
      if(speak||voice)read(reply.answer);
    } catch(error) {
      setMessages(previous=>previous.map(message=>message.id===id?{...message,text:error instanceof Error?error.message:"Request failed."}:message));
      if(confirmationId!==undefined)setMessages(previous=>previous.map(message=>message.id===confirmationId?{...message,confirmation:text}:message));
    } finally {locked.current=false;setBusy(false);}
  }

  function listen() {
    if(listening){recognition.current?.stop();return;}
    const browser=window as SpeechWindow;
    const Speech=browser.SpeechRecognition||browser.webkitSpeechRecognition;
    if(!Speech){setNotice("Speech recognition is unavailable. Try Chrome or Edge.");return;}
    const instance=new Speech();
    recognition.current=instance;
    instance.lang="en-IN";instance.interimResults=false;
    instance.onstart=()=>{setListening(true);setNotice("Listening…");};
    instance.onresult=event=>{setSpeak(true);setNotice("Voice question received");void ask(event.results[0][0].transcript,false,true);};
    instance.onerror=event=>setNotice("Microphone: "+event.error+". You can type instead.");
    instance.onend=()=>{setListening(false);recognition.current=null;};
    try{instance.start();}catch{setNotice("Could not start the microphone.");}
  }

  return <><aside><div className="brand"><span className="logo">D</span><span>deskline<span className="sub">WORKPLACE HELPDESK</span></span></div>
    <button className="new" disabled={busy} onClick={()=>{setMessages([]);if("speechSynthesis" in window)speechSynthesis.cancel();}}>＋ New conversation</button>
    <div className="section">QUICK QUESTIONS</div>{quick.map(text=><button className="sample" key={text} disabled={busy} onClick={()=>void ask(text)}>{text}</button>)}
    <div className="account"><span className="avatar">E</span><span>Demo employee<span className="sub">E102 · HR & IT</span></span></div>
  </aside><main><header><div><span className="status"/> Employee helpdesk</div><label><input type="checkbox" checked={speak} onChange={event=>setSpeak(event.target.checked)}/> Speak replies</label></header>
    <section id="chat" aria-live="polite">{messages.length===0?<div className="intro"><span className="mark">✳</span><h1>How can we help?</h1><p>Ask about workplace policies, your leave balance or IT issues. Get answers backed by policy documents, or open a support ticket.</p><div className="suggestions">{suggestions.map(([label,text])=><button className="sample" key={label} onClick={()=>void ask(text)}><b>{label}</b><span>{text}</span></button>)}</div></div>:messages.map(message=><article key={message.id} className={"bubble "+message.role}>{message.text}{!!message.sources?.length&&<div className="sources">{message.sources.map(source=><details className="source" key={source.id}><summary>{source.id} · {source.title}</summary><p>{source.excerpt}</p></details>)}</div>}{message.confirmation&&<><br/><button className="confirm" disabled={busy} onClick={()=>void ask(message.confirmation!,true,false,message.id)}>Confirm ticket</button></>}</article>)}<div ref={bottom}/></section>
    <footer><form onSubmit={event=>{event.preventDefault();if(question.trim()){void ask(question);setQuestion("");}}}><textarea rows={1} maxLength={1200} placeholder="Ask an HR or IT question..." aria-label="Question" value={question} onChange={event=>setQuestion(event.target.value)} onKeyDown={event=>{if(event.key==="Enter"&&!event.shiftKey){event.preventDefault();event.currentTarget.form?.requestSubmit();}}}/><button type="button" id="mic" className={listening?"active":""} title="Use microphone" aria-label="Use microphone" disabled={busy} onClick={listen}>🎙</button><button id="send" type="submit" disabled={busy}>Send ↑</button></form><p id="notice" role="status">{notice}</p></footer>
  </main></>;
}
createRoot(document.getElementById("root")!).render(<App/>);


