//+------------------------------------------------------------------+
//|                                        HeroZeroExecutionEA.mq5    |
//|         Hero-Zero Cross Broker News Trading System — execution    |
//|                                                                    |
//|  The EA is the "hands": it connects to the Python backend over     |
//|  ZeroMQ (DEALER -> backend ROUTER), receives OPEN/CLOSE commands,  |
//|  places/closes market orders, and replies with the result.        |
//|  No strategy logic lives here.                                     |
//|                                                                    |
//|  Dependency: mql-zmq  (https://github.com/dingmaotu/mql-zmq)       |
//|    copy Include/Zmq -> MQL5/Include/Zmq, libzmq.dll -> MQL5/Libraries|
//|  Enable "Allow DLL imports" in the terminal / EA settings.         |
//|                                                                    |
//|  Wire protocol (pipe-delimited UTF-8 text):                        |
//|    backend -> EA : OPEN|<rid>|<symbol>|<side>|<volume>|<dev>|<cmt> |
//|                    CLOSE|<rid>|<ticket>                            |
//|    EA -> backend : REGISTER|<broker_id>|<login>|<server>          |
//|                    PING|<broker_id>                               |
//|                    REPLY|<rid>|<status>|<ticket>|<price>|<error>  |
//|                      status in {filled, rejected, error, closed}  |
//+------------------------------------------------------------------+
#property strict

#include <Zmq/Zmq.mqh>
#include <Trade/Trade.mqh>

//--- inputs
input string  BackendEndpoint = "tcp://127.0.0.1:5555"; // backend ROUTER address
input string  BrokerId        = "";                      // broker UUID from backend
input long    MagicNumber     = 920619;                  // EA magic number
input int     PollMs          = 100;                      // command poll interval
input int     HeartbeatSec    = 10;                       // PING interval

//--- globals
Context  g_ctx("herozero");
Socket   g_sock(g_ctx, ZMQ_DEALER);
CTrade   g_trade;
datetime g_last_ping = 0;

//+------------------------------------------------------------------+
int OnInit()
  {
   if(BrokerId == "")
     {
      Print("HeroZero EA: BrokerId input is required (UUID from backend).");
      return(INIT_PARAMETERS_INCORRECT);
     }

   g_sock.setIdentity(BrokerId);            // ROUTER addresses us by this id
   g_sock.setLinger(0);
   if(!g_sock.connect(BackendEndpoint))
     {
      Print("HeroZero EA: failed to connect to ", BackendEndpoint);
      return(INIT_FAILED);
     }

   g_trade.SetExpertMagicNumber(MagicNumber);
   // Filling mode is set per traded symbol in HandleOpen (the EA may trade a
   // symbol other than the chart it's attached to).

   SendRegister();
   EventSetMillisecondTimer(PollMs);
   Print("HeroZero EA connected to ", BackendEndpoint, " as broker ", BrokerId);
   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
void OnDeinit(const int reason)
  {
   EventKillTimer();
   g_sock.disconnect(BackendEndpoint);
  }

//+------------------------------------------------------------------+
void OnTimer()
  {
   // Heartbeat so the backend knows we are alive.
   if(TimeCurrent() - g_last_ping >= HeartbeatSec)
     {
      SendRaw("PING|" + BrokerId);
      g_last_ping = TimeCurrent();
     }

   // Drain any pending commands (non-blocking).
   ZmqMsg msg;
   while(g_sock.recv(msg, ZMQ_DONTWAIT))
     {
      string text = msg.getData();
      if(StringLen(text) > 0)
         HandleCommand(text);
     }
  }

//+------------------------------------------------------------------+
void HandleCommand(const string text)
  {
   string p[];
   int n = StringSplit(text, '|', p);
   if(n < 2)
      return;

   string kind = p[0];
   string rid  = p[1];

   if(kind == "OPEN" && n >= 6)
      HandleOpen(rid, p[2], p[3], (double)StringToDouble(p[4]),
                 (int)StringToInteger(p[5]), (n >= 7 ? p[6] : ""));
   else if(kind == "CLOSE" && n >= 3)
      HandleClose(rid, (ulong)StringToInteger(p[2]));
  }

//+------------------------------------------------------------------+
void HandleOpen(const string rid, const string symbol, const string side,
                const double volume, const int deviation, const string comment)
  {
   if(!SymbolSelect(symbol, true))
     {
      Reply(rid, "error", 0, 0.0, "unknown symbol");
      return;
     }
   // Use the filling mode this symbol actually allows, otherwise a broker that
   // requires FOK/IOC rejects the order with "Unsupported filling mode".
   g_trade.SetTypeFillingBySymbol(symbol);
   g_trade.SetDeviationInPoints(deviation);

   bool ok = false;
   if(side == "buy")
      ok = g_trade.Buy(volume, symbol, 0.0, 0.0, 0.0, comment);
   else if(side == "sell")
      ok = g_trade.Sell(volume, symbol, 0.0, 0.0, 0.0, comment);
   else
     {
      Reply(rid, "error", 0, 0.0, "bad side");
      return;
     }

   uint retcode = g_trade.ResultRetcode();
   if(ok && (retcode == TRADE_RETCODE_DONE || retcode == TRADE_RETCODE_PLACED ||
             retcode == TRADE_RETCODE_DONE_PARTIAL))
     {
      // ResultOrder() is the position ticket on hedging accounts.
      ulong  ticket = g_trade.ResultOrder();
      double price  = g_trade.ResultPrice();
      Reply(rid, "filled", ticket, price, "");
     }
   else
     {
      Reply(rid, "rejected", 0, 0.0, g_trade.ResultRetcodeDescription());
     }
  }

//+------------------------------------------------------------------+
void HandleClose(const string rid, const ulong ticket)
  {
   if(g_trade.PositionClose(ticket))
     {
      double price = g_trade.ResultPrice();
      Reply(rid, "closed", ticket, price, "");
     }
   else
     {
      Reply(rid, "error", ticket, 0.0, g_trade.ResultRetcodeDescription());
     }
  }

//+------------------------------------------------------------------+
void Reply(const string rid, const string status, const ulong ticket,
           const double price, const string err)
  {
   string clean_err = err;
   StringReplace(clean_err, "|", "/");
   SendRaw("REPLY|" + rid + "|" + status + "|" + (string)ticket + "|" +
           DoubleToString(price, _Digits) + "|" + clean_err);
  }

//+------------------------------------------------------------------+
void SendRegister()
  {
   long   login  = AccountInfoInteger(ACCOUNT_LOGIN);
   string server = AccountInfoString(ACCOUNT_SERVER);
   SendRaw("REGISTER|" + BrokerId + "|" + (string)login + "|" + server);
   g_last_ping = TimeCurrent();
  }

//+------------------------------------------------------------------+
void SendRaw(const string text)
  {
   ZmqMsg msg(text);
   g_sock.send(msg, true);   // ZMQ_DONTWAIT
  }
//+------------------------------------------------------------------+
