const fs=require('fs'),vm=require('vm'),assert=require('assert');
const src=name=>fs.readFileSync(name,'utf8').split('<script>')[1].split('</script>')[0];
const fake={dl:{},info:{append(...items){this.items=items}},document:{createElement:()=>({})},fetch:async()=>({json:()=>({assets:['VISUTE-arm64.img.xz','VISUTE-armhf.img.xz','SHA256SUMS'].map(name=>({name,size:1048576,browser_download_url:name}))})})}
vm.runInNewContext(src('index.html'),fake)
setImmediate(()=>{assert.equal(fake.dl.href,'VISUTE-arm64.img.xz');assert.equal(fake.info.items[1].href,'VISUTE-armhf.img.xz');console.log('Both release selectors pass')})
const sent=[],a={dataset:{k:'A'},setPointerCapture(){}},up={...a,dataset:{k:'U'}};
const ctx={location:{hash:'#secret',host:'localhost'},library:{},rom:{},wide:{},document:{documentElement:{},querySelector:()=>({}),querySelectorAll:()=>[],elementFromPoint:x=>x?a:up},WebSocket:class {constructor(){this.readyState=1;this.bufferedAmount=0;ctx.ws=this}send(data){sent.push(data)}},setInterval(){}}
vm.runInNewContext(src('pad.html'),ctx)
ctx.ws.onopen();ctx.onpointerdown({target:a,pointerId:1,clientX:1});ctx.onpointerdown({target:up,pointerId:2,clientX:0});ctx.onpointerup({pointerId:1});ctx.onblur()
assert.deepEqual(sent,['secret','A','AU','U','']);console.log('Multitouch sequence and focus loss pass')
