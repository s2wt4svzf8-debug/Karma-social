  const cupNames={duo:'DUO CUP',chaos:'CHAOS WEEKEND',express:'EXPRESS CUP'};
  const cupRules=['switch','shuffle','reverse','freeze'];
  function cupText(k){
    if(k==='duo')return cxText('2 prieš 2. Tu ir žaidėjas priešais tave esate komanda.','2 vs 2. The player opposite you is your teammate.','2 на 2. Игрок напротив тебя в твоей команде.');
    if(k==='express')return cxText('Dvikova su 6 kortomis ant stalo. Kaladė nepildoma.','Duel with six table cards and no refills.','Дуэль с шестью картами на столе без добора.');
    return cxText('Dvikova su 4 efektais. 5 keičia kortas, 7 maišo, 8 keičia kryptį, 4 praleidžia ėjimą.','Four effects. 5 swaps, 7 shuffles, 8 reverses, 4 skips.','Четыре эффекта. 5 меняет карты, 7 перемешивает, 8 меняет направление, 4 пропускает ход.');
  }
  function eventsPage(){
    const t=cxText, duel=t('Dvikova','Duel','Дуэль'), best=t('iki 2 pergalių','first to 2 wins','до 2 побед');
    const card=(id,key,glyph,style,desc)=>{
      const x=playerProfile.cups?.[key];
      const score=x?.status==='active'?' · '+x.score.join(' : '):'';
      return modeCard(id,glyph,style,cupNames[key],desc+score);
    };
    quickPage('KARMA EVENTS',`<section class="seriesPage kEvents" data-no-i18n>
      <button type="button" class="kWeekly" id="eventWeekly">
        <small>RANKED · ${t("KAS SAVAITĘ","WEEKLY","ЕЖЕНЕДЕЛЬНО")}</small>
        <strong>${t("Savaitės taurė","Weekly Cup","Кубок недели")}</strong>
        <span>${t("10 partijų · Rezultatai ir taisyklės","10 matches · Standings and rules","10 матчей · Таблица и правила")}</span>
      </button>
      <div class="modeChoices">
        ${card('eventDuo','duo','♠♠','duoGlyph','2 × 2 · '+best)}
        ${card('eventChaos','chaos','⤨','chaosGlyph',duel+' · '+best)}
        ${card('eventExpress','express','ϟ','expressGlyph',duel+' · '+best)}
        ${modeCard('eventKnockout','♛','classicGlyph','KNOCKOUT',t('Prieš botus · 4 → 3 → 2 → 1','Versus bots · 4 → 3 → 2 → 1','С ботами · 4 → 3 → 2 → 1'))}
      </div></section>`,'modeBack');
  }
  function cupPage(k){
    if(!Object.hasOwn(cupNames,k))return;
    const t=cxText,run=playerProfile.cups?.[k], ongoing=run?.status==='active';
    const score=run?.score||[0,0];
    const label=run?.status==='won'?t('Taurė laimėta','Cup won','Кубок выигран'):run?.status==='lost'?t('Serija baigta','Series over','Серия завершена'):t('Iki dviejų pergalių','First to two wins','До двух побед');
    quickPage(cupNames[k],`<section class="seriesPage kEvents" data-no-i18n>
      <div class="eventHero"><small>${label}</small><h2>${score.join(" : ")}</h2><p>${t("Prieš botus","Against bots","С ботами")}</p></div>
      <p class="modeNotice">${cupText(k)} ${t("Laimėk 2 partijas. Be įnašo.","Win 2 matches. Free entry.","Выиграй 2 матча. Без взноса.")}</p>
      <button type="button" class="action seriesWide" id="cupBots" data-cup="${k}">${ongoing?t("Tęsti su botais","Continue vs bots","Продолжить с ботами"):t("Žaisti su botais","Play vs bots","Играть с ботами")}</button>
      <button type="button" class="action secondary seriesWide" id="cupFriends" data-cup="${k}">${t("Kurti privatų turnyrą","Create private cup","Создать закрытый турнир")} · ${k==="duo"?4:2}</button>
      <p class="modeNotice">${t("Draugams perduok kambario kodą. Tarp etapų visi patvirtina kitą partiją.","Share the room code. Everyone confirms the next round.","Передай друзьям код. Каждый подтверждает новый раунд.")}</p>
      <div class="seriesCount">🏆 ${t("Laimėtos taurės","Cups won","Кубков выиграно")} · ${Number(playerProfile.cupTitles?.[k])||0}</div></section>`,'eventsBack');
  }
  function localCup(k,win,quit=false){
    const p=playerProfile;
    p.cups ||= {};
    const old=p.cups[k],score=old?.status==='active'?[...old.score]:[0,0];
    if(quit)score[1]=2;
    else score[win?0:1]++;
    const status=score[0]===2?'won':score[1]===2?'lost':'active';
    p.cups[k]={status,score};
    if(status==='won'){p.cupTitles||={};p.cupTitles[k]=(p.cupTitles[k]||0)+1;}
    saveProfile();
    return {kind:k,status,score};
  }
  function cupSummary(k,score){
    const msg=score[0]===2?cxText('Taurė laimėta!','Cup won!','Кубок выигран!'):score[1]===2?cxText('Serija baigta','Series over','Серия завершена'):cxText('Iki 2 pergalių','First to 2 wins','До 2 побед');
    return '<div class="kScore" data-no-i18n><small>'+cupNames[k]+' · '+msg+'</small><b>'+score.join(' : ')+'</b></div>';
  }
