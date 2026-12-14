//! Experimental Bolt session bridge; reuses the pinned permissive upstream
//! discovery, authentication, cleanup and pairing implementation.
use std::{io::{BufRead,Write},process::ExitCode,time::Duration};
use openlogi_hid::{ReceiverFamily,ReceiverSelector,PairingCommand,PairingEvent};
use openlogi_hid::pairing::{DiscoveredDevice,PasskeyMethod,Click};
use serde_json::json;

fn emit(value:serde_json::Value) {
    let mut out=std::io::stdout().lock();
    let _=writeln!(out,"{value}");
    let _=out.flush();
}
#[derive(Debug,PartialEq,Eq)]
enum Input { Select(usize), Cancel, Invalid }
fn parse_input(line:&str)->Input {
    let s=line.trim();
    if s=="cancel" { return Input::Cancel; }
    if let Some(id)=s.strip_prefix("select ").and_then(|id| id.parse::<usize>().ok()) {
        if id>0 { return Input::Select(id); }
    }
    Input::Invalid
}
pub fn command()->ExitCode {
    let args:Vec<_>=std::env::args().skip(2).collect();
    if args.len()!=4 || args[2]!="--experimental" || args[3]!="--confirm" {
        eprintln!("Usage: pair-bolt <decimal-pid> <uid> --experimental --confirm");
        return ExitCode::FAILURE;
    }
    let Ok(pid)=args[0].parse::<u16>() else { eprintln!("Invalid receiver product");return ExitCode::FAILURE; };
    if pid!=0xc548 || args[1].trim().is_empty() {
        eprintln!("Only the original c548 Bolt receiver is enabled for experimental pairing.");
        return ExitCode::FAILURE;
    }
    let rt=match tokio::runtime::Builder::new_current_thread().enable_all().build() {
        Ok(rt)=>rt,Err(e)=>{eprintln!("{e}");return ExitCode::FAILURE;}
    };
    rt.block_on(run(pid,&args[1]))
}
async fn run(pid:u16,uid:&str)->ExitCode {
    let found=match tokio::time::timeout(Duration::from_secs(20),openlogi_hid::list_pairing_receivers()).await {
        Ok(Ok(r))=>r,_=>{eprintln!("Cannot verify selected Bolt receiver");return ExitCode::FAILURE;}
    };
    let matches:Vec<_>=found.iter().filter(|r|r.uid.as_deref().is_some_and(|s|s.eq_ignore_ascii_case(uid))).collect();
    if matches.len()!=1 || matches[0].product_id!=pid || matches[0].family!=ReceiverFamily::Bolt || matches[0].uid.as_deref()!=Some(uid) {
        eprintln!("Selected Bolt receiver missing or ambiguous");return ExitCode::FAILURE;
    }
    let before=crate::bolt_status::selected_count(uid).await;
    if before==Some(6) {
        emit(json!({"event":"error","message":"No free pairing slot: Bolt receiver reports six persistent pairings."}));
        return ExitCode::FAILURE;
    }
    let (input_tx,mut input_rx)=tokio::sync::mpsc::unbounded_channel();
    std::thread::spawn(move||{
        for line in std::io::stdin().lock().lines() {
            match line {
                Ok(s)=>{let command=parse_input(&s);let cancel=command==Input::Cancel;
                    if input_tx.send(command).is_err()||cancel{return;}
                }
                Err(_)=>break,
            }
        }
        let _=input_tx.send(Input::Cancel);
    });
    let (cmd_tx,cmd_rx)=tokio::sync::mpsc::unbounded_channel();
    let (evt_tx,mut evt_rx)=tokio::sync::mpsc::unbounded_channel();
    let backend=openlogi_hid::host::backend();
    let target=ReceiverSelector::ReceiverUid{product_id:pid,uid:uid.to_owned()};
    let session=openlogi_hid::pairing::run_pairing(&*backend,target,cmd_rx,evt_tx);
    tokio::pin!(session);
    let mut candidates:Vec<DiscoveredDevice>=Vec::new();
    let mut selected=false;
    let mut cancelled=false;
    let mut slot=None;
    let result=loop {
        tokio::select! {
            r=&mut session=>break r,
            input=input_rx.recv(),if !cancelled=>match input {
                Some(Input::Select(id)) if !selected && id<=candidates.len()=>{
                    if let Some(d)=candidates.get(id-1).cloned() {
                        selected=true;
                        let _=cmd_tx.send(PairingCommand::Pair(d));
                        emit(json!({"event":"selected","id":id}));
                    }
                }
                Some(Input::Cancel)|None=>{
                    cancelled=true;
                    let _=cmd_tx.send(PairingCommand::Cancel);
                }
                _=>emit(json!({"event":"selection_error","message":"Select one currently discovered device only."})),
            },
            event=evt_rx.recv()=>match event {
                Some(PairingEvent::Searching)=>emit(json!({"event":"searching"})),
                Some(PairingEvent::DeviceFound(d)) if !selected && !cancelled=>{
                    if !candidates.iter().any(|old|old.address==d.address) && candidates.len()<64 {
                        let name:String=d.name.chars().filter(|c|!c.is_control()).take(120).collect();
                        candidates.push(d);
                        emit(json!({"event":"device_found","id":candidates.len(),"name":name}));
                    }
                }
                Some(PairingEvent::Passkey(PasskeyMethod::Keyboard(digits))) if selected && !cancelled=>{
                    emit(json!({"event":"passkey","method":"keyboard","digits":digits}));
                }
                Some(PairingEvent::Passkey(PasskeyMethod::Pointer{clicks,..})) if selected && !cancelled=>{
                    let sequence:Vec<_>=clicks.iter().map(|c|match c{Click::Left=>"Left",Click::Right=>"Right"}).collect();
                    emit(json!({"event":"passkey","method":"pointer","clicks":sequence}));
                }
                Some(PairingEvent::Paired{slot:s})=>slot=Some(s),
                Some(_)=>{},
                None=>break session.await,
            },
        }
    };
    while let Ok(event)=evt_rx.try_recv(){
        if let PairingEvent::Paired{slot:s}=event{slot=Some(s);}
    }
    match (result,slot){
        (Ok(()),Some(s))=>{
            emit(json!({"event":"verifying","slot":s}));
            let after=crate::bolt_status::selected_count(uid).await;
            let verification=match dk_unifier_core::verify_count_change(before,after,1,6) {
                dk_unifier_core::CountVerification::Verified=>"count_verified",
                dk_unifier_core::CountVerification::Unexpected=>"count_unexpected",
                dk_unifier_core::CountVerification::Unavailable=>"count_unavailable",
            };
            emit(json!({"event":"paired","slot":s,"verification":verification,"before_count":before,"after_count":after}));
            ExitCode::SUCCESS
        }
        (Err(e),_)=>{emit(json!({"event":"error","message":e.to_string()}));ExitCode::FAILURE}
        _=>{eprintln!("Bolt session ended without a confirmed slot");ExitCode::FAILURE}
    }
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test] fn explicit_selection_only(){
        assert_eq!(parse_input("select 2\n"),Input::Select(2));
        assert_eq!(parse_input("select 0"),Input::Invalid);
        assert_eq!(parse_input("select -1"),Input::Invalid);
        assert_eq!(parse_input("2"),Input::Invalid);
        assert_eq!(parse_input("cancel"),Input::Cancel);
    }
}
