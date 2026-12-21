(async()=>{const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));const D=dateStr(new Date());
__M.cams=[{camera:"Хотон-1",user:"bat",cls:"Хонь",pd:2,alarm:false,seen:D+" 12:00:00",age:30,alarm_age:60,alarm_time:D+" 11:59:30",alarm_cls:"Чоно",alarm_pd:95,alarm_detected:D+" 11:59:28"},
{camera:"Хашаа-2",user:"dorj",cls:"Үхэр",pd:1,alarm:false,seen:"2026-12-18 08:00:00",age:400,alarm_age:null},
{camera:"Өвөлжөө",user:"tuya",cls:"Ямаа",pd:4,alarm:false,seen:D+" 12:00:40",age:20,alarm_age:900,alarm_time:D+" 11:45:00",alarm_cls:"Баавгай",alarm_pd:80}];
await sleep(200);document.querySelector('[data-lrole="admin"]').click();$("lPass").value="adminpw";$("loginForm").requestSubmit();await sleep(1500);location.hash="#dashboard";})();
