  let offer=null,offerSeq=0;
  async function guestOffer(){
    const seq=++offerSeq;
    if(!window.KarmaAccounts?.hosted || active())return null;
    const c=new AbortController(),timer=setTimeout(()=>c.abort(),3500);
    try{
      const response=await fetch('/api/guest-offer',{cache:'no-store',signal:c.signal});
      const data=response.ok?await response.json():null;
      if(seq!==offerSeq||active())return null;
      return offer=data?.mode==='house' ? data : null;
    }catch{if(seq===offerSeq)offer=null;return null;}
    finally{clearTimeout(timer);}
  }
  const guestHouse=()=>!active()&&offer?.mode==='house';
  const localAdEnabled = () => guestHouse() || (window.KARMA_LOCAL_PREVIEW === true && !window.KARMA_ACCOUNTS_HOSTED && !active());
  const rewardMode = () => guestHouse()?'house':localAdEnabled()?'demo':'off';
