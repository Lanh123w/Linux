const clean = text => (text || '').normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
let last;
async function focusMedia(msg) {
  const title=clean(msg.title);
  const tabs=(await chrome.tabs.query({})).filter(t=>!t.incognito);
  const same=t=>title && (clean(t.title)===title || clean(t.title).includes(title));
  const audible=tabs.filter(t=>t.audible);
  const exact=audible.filter(same);
  const matching=tabs.filter(same);
  let tab=exact.length===1 ? exact[0] :
    (msg.playing && audible.length===1 ? audible[0] :
    (matching.length===1 ? matching[0] : matching.find(t=>t.id===last)));
  if(!tab)return false;
  await chrome.tabs.update(tab.id,{active:true});
  const win=await chrome.windows.get(tab.windowId);
  if(win.state==='minimized')await chrome.windows.update(win.id,{state:'normal'});
  await chrome.windows.update(tab.windowId,{focused:true});
  last=tab.id;
  return true;
}
function connect(){
  const port=chrome.runtime.connectNative('os.nova.media');
  port.onMessage.addListener(async msg=>{
    try {port.postMessage({ok:await focusMedia(msg)});}
    catch {port.postMessage({ok:false});}
  });
  port.onDisconnect.addListener(()=>{void chrome.runtime.lastError;setTimeout(connect,5000);});
}
connect();
