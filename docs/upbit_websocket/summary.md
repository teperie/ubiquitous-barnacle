<article class="rm-Article" id="content"><header class="headline-container21aRBSn8Bqg6 headline-container_basic1DFntTggitfX" data-raycast-oas="false"><div style="position: absolute; top: 0px; right: 0px; z-index: 50;"></div><div class="headline-container-grid-itemGdPV-VbhShYs button-containerobFfV0vf6giV"><div id="content-head"><h1 class="Title Title1">WebSocket 사용 및 에러 안내</h1></div></div><div class="rm-Markdown markdown-body grid-item excerptT2m-MzSJGRK7" data-testid="RDMD"><p>업비트 WebSocket 연결 및 데이터 수신을 위한 사용 안내입니다.</p></div></header><div class="rm-Markdown markdown-body content-body" data-testid="RDMD"><h2 class="heading heading-2 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="endpoint"></div><div class="heading-text"><div id="section-endpoint" class="heading-anchor_backwardsCompatibility"></div>Endpoint</div><a aria-label="Skip link to Endpoint" class="heading-anchor-icon fa fa-anchor" href="#endpoint"></a></h2>
<p>업비트 WebSocket Endpoint는 아래와 같습니다. 조회하고자 하는 데이터의 분류에 따라 세부 Endpoint가 구분됩니다.</p>
<blockquote>
<p><strong>시세(Quotation)</strong>: wss://api.upbit.com/websocket/v1 </p>
<p><strong>자산 및 주문(Exchange)</strong>: wss://api.upbit.com/websocket/v1/private </p>
</blockquote>
<br>
<h2 class="heading heading-2 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="tls"></div><div class="heading-text"><div id="section-tls" class="heading-anchor_backwardsCompatibility"></div>TLS</div><a aria-label="Skip link to TLS" class="heading-anchor-icon fa fa-anchor" href="#tls"></a></h2>
<p>업비트 Open API는 회원님의 정보를 안전하게 보호하기 위해 TLS 1.2 이상 버전만 지원합니다.<br>
TLS 1.2 미만 버전은 더 이상 지원되지 않으므로, <strong>최소 TLS 1.2 이상으로 업그레이드</strong>해 주시기 바랍니다(TLS 1.3 권장 버전).</p>
<br>
<h2 class="heading heading-2 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="인증"></div><div class="heading-text"><div id="section-인증" class="heading-anchor_backwardsCompatibility"></div>인증</div><a aria-label="Skip link to 인증" class="heading-anchor-icon fa fa-anchor" href="#인증"></a></h2>
<p>Exchange 데이터를 수신하기 위해 WebSocket을 <button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang- theme-light" data-lang="" name="" tabindex="0"><span class="cm-s-neo" data-testid="SyntaxHighlighter">wss://api.upbit.com/websocket/v1/private</span></code> 도메인으로 연결하는 경우 인증이 필요합니다. <a target="_self" href="/kr/reference/auth">인증</a> 가이드를 참고하여 생성한 JWT 토큰을 Authorization 헤더에 반드시 포함하여 요청해야 합니다. Bearer 인증을 지원하며, 아래와 같은 형식으로 입력합니다.</p>
<blockquote>
<p>Authorization: Bearer eyJhb...d8sTw</p>
</blockquote>
<div class="rdmd-html"><div class="callout-section">
  <div class="callout-title">
    <i class="fa-solid fa-circle-exclamation"></i>  WebSocket 클라이언트 사용 시 헤더 설정을 지원하지 않을 수 있습니다.</div>
    wscat과 같은 일부 WebSocket 클라이언트들은 커스텀 헤더 설정을 지원하지 않으므로 Exchange 데이터 수신 확인이 어려울 수 있습니다. 클라이언트 선택 전 헤더 지원 여부를 확인하시고, 필요한 경우 아래 구현 가이드를 참고하여 구현 후 사용하시기를 권장드립니다. 
</div></div>
<br>
<h2 class="heading heading-2 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="요청-수-제한"></div><div class="heading-text"><div id="section-요청-수-제한" class="heading-anchor_backwardsCompatibility"></div>요청 수 제한</div><a aria-label="Skip link to 요청 수 제한" class="heading-anchor-icon fa fa-anchor" href="#요청-수-제한"></a></h2>
<p>WebSocket 요청 수 제한 정책은 <a target="_self" href="/kr/reference/rate-limits">요청 수 제한(Rate Limits)</a>문서를 참조하시기 바랍니다.</p>
<br>
<h2 class="heading heading-2 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="에러-안내"></div><div class="heading-text"><div id="section-에러-안내" class="heading-anchor_backwardsCompatibility"></div>에러 안내</div><a aria-label="Skip link to 에러 안내" class="heading-anchor-icon fa fa-anchor" href="#에러-안내"></a></h2>
<p>WebSocket 연결 후 요청에 대한 에러 발생 시, 응답은 다음과 같은 JSON 형식으로 반환됩니다. </p>
<div class="CodeTabs CodeTabs_initial theme-light"><div class="CodeTabs-toolbar" role="tablist"><button aria-selected="true" class="CodeTabs_active" role="tab" type="button">Error Response</button><button aria-selected="false" class="" role="tab" type="button">Example - INVALID_AUTH</button></div><div class="CodeTabs-inner" role="tabpanel"><pre><button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang-json theme-light" data-lang="json" name="Error Response" tabindex="0"><div class="cm-s-neo" data-testid="SyntaxHighlighter">{
  <span class="cm-property">"error"</span>: {
    <span class="cm-property">"name"</span>: <span class="cm-string">"ERRPR_CODE"</span>,
    <span class="cm-property">"message"</span>: <span class="cm-string">"ERROR_MESSAGE"</span>
  }
}
</div></code></pre><pre><button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang-json theme-light" data-lang="json" name="Example - INVALID_AUTH" tabindex="0"><div class="cm-s-neo" data-testid="SyntaxHighlighter">{
  <span class="cm-property">"error"</span>: {
    <span class="cm-property">"name"</span>: <span class="cm-string">"INVALID_AUTH"</span>,
    <span class="cm-property">"message"</span>: <span class="cm-string">"인증 정보가 올바르지 않습니다."</span>
  }
}
</div></code></pre></div></div>
<p>반환될 수 있는 주요 에러 코드 목록은 아래와 같습니다.</p>
<div class="rdmd-html"><table class="custom-table">
  <thead>
    <tr>
      <th class="feature-col"><code>error.name</code></th>
      <th class="feature-col">발생 이유</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td class="code-col"><code>INVALID_AUTH</code></td>
      <td>인증 정보 누락 또는 인증 토큰 검증 실패</td>
    </tr>
    <tr>
      <td class="code-col"><code>WRONG_FORMAT</code></td>
      <td>요청 형식 위반</td>
    </tr>
    <tr>
      <td class="code-col"><code>NO_TICKET</code></td>
      <td>티켓 필드 누락</td>
    </tr>
    <tr>
      <td class="code-col"><code>NO_TYPE</code></td>
      <td>타입 필드 누락</td>
    </tr>
    <tr>
      <td class="code-col"><code>NO_CODES</code></td>
      <td>코드 필드 누락</td>
    </tr>
    <tr>
      <td class="code-col"><code>INVALID_PARAM</code></td>
      <td>필수 요청 파라미터 누락 또는 지원하지 않는 값 요청</td>
    </tr>
  </tbody>
</table></div>
<br>
<h2 class="heading heading-2 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="데이터-항목"></div><div class="heading-text"><div id="section-데이터-항목" class="heading-anchor_backwardsCompatibility"></div>데이터 항목</div><a aria-label="Skip link to 데이터 항목" class="heading-anchor-icon fa fa-anchor" href="#데이터-항목"></a></h2>
<p>업비트 WebSocket을 통해 조회 및 구독할 수 있는 데이터 항목은 다음과 같습니다. </p>
<div class="rdmd-html"><style>
.category-label {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 9px;
  font-weight: 500;
  font-size: 0.65rem;
  color: #fff;
  margin-right: 6px;
  margin-bottom: 2px;
  letter-spacing: 0.01em;
  background: #228be6; /* 기본 파란색, 각 라벨에서 덮어씀 */
  user-select: none;
  vertical-align: middle;
  line-height: 1.1;
  box-shadow: none;
}
.quotation {
  background: #f5f6fa;   /* 연한 회색 */
  color: #222;
  border: 1px solid #bdbdbd;
}

.exchange {
  background: #444950;   /* 진한 회색 */
  color: #fff;
  border: 1px solid #444950;
}
</style>

<table class="custom-table">
  <thead>
    <tr>
      <th>데이터 항목(type)</th>
      <th>설명</th>
      <th>지원 형식</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td class="code-col"><span class="category-label quotation">Quotation</span><br><b><code>ticker</code></b></td>
      <td>현재가 데이터 수신</td>
      <td>스냅샷, 실시간 스트림</td>
    </tr>
    <tr>
      <td class="code-col"><span class="category-label quotation">Quotation</span><br><b><code>trade</code></b></td>
      <td>체결 데이터 수신</td>
      <td>스냅샷, 실시간 스트림</td>
    </tr>
    <tr>
      <td class="code-col"><span class="category-label quotation">Quotation</span><br><b><code>orderbook</code></b></td>
      <td>호가 데이터 수신</td>
      <td>스냅샷, 실시간 스트림</td>
    </tr>
    <tr>
      <td class="code-col"><span class="category-label quotation">Quotation</span><br><b><code>candle.{unit}</code></b></td>
      <td>캔들(초봉, 분봉) 데이터 수신</td>
      <td>스냅샷, 실시간 스트림</td>
    </tr>
    <tr>
      <td class="code-col"><span class="category-label exchange">Exchange</span><br><b><code>myAsset</code></b></td>
      <td>내 자산 데이터 수신</td>
      <td>실시간 스트림</td>
    </tr>
    <tr>
      <td class="code-col"><span class="category-label exchange">Exchange</span><br><b><code>myOrder</code></b></td>
      <td>내 주문 데이터 수신</td>
      <td>실시간 스트림</td>
    </tr>
  </tbody>
</table></div>
<br>
<h2 class="heading heading-2 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="데이터-유형"></div><div class="heading-text"><div id="section-데이터-유형" class="heading-anchor_backwardsCompatibility"></div>데이터 유형</div><a aria-label="Skip link to 데이터 유형" class="heading-anchor-icon fa fa-anchor" href="#데이터-유형"></a></h2>
<p>WebSocket을 통해 수신할 수 있는 데이터는 스냅샷 데이터와 실시간 스트림의 두가지 유형으로 구분됩니다. </p>
<ul>
<li><strong>스냅샷</strong> 데이터란, 요청 시점의 정보를 1회 수신하는 방식입니다. </li>
<li><strong>실시간 스트림</strong>은 WebSocket 연결이 유지되는 동안 지속적으로 정보가 수신되는 방식으로, 데이터 항목에 따라 일정한 갱신 주기마다 또는 이벤트가 발생하는 시점에 정보를 수신할 수 있습니다. </li>
</ul>
<p>사용자는 WebSocket 채널을 통해 서버로 스냅샷 데이터와 실시간 스트림 데이터 전송을 요청하는 메세지를 송신할 수 있으며, 특정 유형의 데이터만을 요청할 수도 있습니다. 항목 별로 지원하는 데이터 유형을 확인하고 용도에 맞게 조회하여 사용하시기 바랍니다. </p>
<br>
<h2 class="heading heading-2 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="요청-메세지의-구조와-형식"></div><div class="heading-text"><div id="section-요청-메세지의-구조와-형식" class="heading-anchor_backwardsCompatibility"></div>요청 메세지의 구조와 형식</div><a aria-label="Skip link to 요청 메세지의 구조와 형식" class="heading-anchor-icon fa fa-anchor" href="#요청-메세지의-구조와-형식"></a></h2>
<p>데이터 전송 요청 메세지는 JSON Array형식으로, 아래와 같은 JSON Object들을 포함해야 합니다.</p>
<br>
<h3 class="heading heading-3 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="ticket-object"></div><div class="heading-text"><div id="section-ticket-object" class="heading-anchor_backwardsCompatibility"></div>Ticket Object</div><a aria-label="Skip link to Ticket Object" class="heading-anchor-icon fa fa-anchor" href="#ticket-object"></a></h3>
<p>배열의 첫번째 요소로 Ticket Object를 입력합니다. Ticket Object 명세는 아래와 같습니다.</p>
<div class="rdmd-html"><div style="margin-left: 20px;">
  <table class="custom-table">
    <thead>
      <tr>
        <th class="feature-col">필드명</th>
        <th class="feature-col">형식</th>
        <th class="feature-col">필수 여부</th>
        <th class="feature-col">설명</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td class="code-col">ticket</td>
        <td>String</td>
        <td>Required</td>
        <td>요청 티켓의 고유 식별자. UUID 등 고유성을 보장하는 문자열을 사용합니다.</td>
      </tr>
    </tbody>
  </table>
</div></div>
<br>
<h3 class="heading heading-3 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="data-type-object"></div><div class="heading-text"><div id="section-data-type-object" class="heading-anchor_backwardsCompatibility"></div>Data Type Object</div><a aria-label="Skip link to Data Type Object" class="heading-anchor-icon fa fa-anchor" href="#data-type-object"></a></h3>
<p>배열의 두번째 요소 부터 조회하고자 하는 데이터 요청 Object를 입력합니다. 2개 이상의 Object를 입력하여 동시에 여러 데이터를 요청 및 수신할 수 있습니다. 데이터 구독 요청의 공통 필드인 <button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang- theme-light" data-lang="" name="" tabindex="0"><span class="cm-s-neo" data-testid="SyntaxHighlighter">type</span></code> 필드를 제외한 <strong>항목별 요청 Object 명세와 응답 명세는 항목별 Reference 문서를 참고해주시기 바랍니다. </strong></p>
<div class="rdmd-html"><div style="margin-left: 20px;">
  <table class="custom-table">
    <thead>
      <tr>
        <th class="feature-col">필드명</th>
        <th class="feature-col">형식</th>
        <th class="feature-col">필수 여부</th>
        <th class="feature-col">설명</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td class="code-col">type</td>
        <td>String</td>
        <td>Required</td>
        <td>수신하고자 하는 데이터 항목. <code>ticker</code>, <code>trade</code>, <code>orderbook</code>, <code>candle.{unit}</code>, <code>myAsset</code>, <code>myOrder</code> 중 하나를 입력할 수 있습니다.</td>
      </tr>
      <tr>
				<td class="code-col">codes</td>
        <td>String</td>
        <td>Conditional</td>
        <td>조회하고자 하는 페어 목록. type 필드가 <code>ticker</code>, <code>trade</code>, <code>orderbook</code>, <code>candle.{unit}</code> 인 경우 필수(Required), <code>myOrder</code>인 경우 선택적으로 사용할 수 있습니다.</td>
      </tr>
      <tr>
				<td class="code-col">level</td>
        <td>String</td>
        <td>Optional</td>
        <td>호가 모아보기 단위. type 필드가 <code>orderbook</code>인 경우에만 선택적으로 사용할 수 있습니다.</td>
			</tr>
      <tr>
        <td class="code-col">is_only_snapshot</td>
        <td>String</td>
        <td>Optional</td>
				<td>스냅샷만 요청. type 필드가 <code>ticker</code>, <code>trade</code>, <code>orderbook</code>, <code>candle.{unit}</code> 인 경우에만 선택적으로 사용할 수 있습니다.</td>
      </tr>
      <tr>
        <td class="code-col">is_only_realtime</td>
        <td>String</td>
        <td>Optional</td>
        <td>실시간 스트림만 요청. type 필드가 <code>ticker</code>, <code>trade</code>, <code>orderbook</code>, <code>candle.{unit}</code> 인 경우에만 선택적으로 사용할 수 있습니다.</td>
      </tr>
    </tbody>
  </table>
</div>
</div>
<h3 class="heading heading-3 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="format-object"></div><div class="heading-text"><div id="section-format-object" class="heading-anchor_backwardsCompatibility"></div>Format Object</div><a aria-label="Skip link to Format Object" class="heading-anchor-icon fa fa-anchor" href="#format-object"></a></h3>
<p>배열의 마지막 요소로 Format Object를 입력합니다. 설정에 따라 일반 포맷, SIMPLE 포맷, 또는 배열 포맷으로 데이터를 수신할 수 있습니다. SIMPLE 포맷은 각 필드의 key 값이 축약어 형태로 반환되는 포맷입니다. 예를 들어 <button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang- theme-light" data-lang="" name="" tabindex="0"><span class="cm-s-neo" data-testid="SyntaxHighlighter">market</span></code> 필드는 <button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang- theme-light" data-lang="" name="" tabindex="0"><span class="cm-s-neo" data-testid="SyntaxHighlighter">mk</span></code>으로 표기됩니다. 많은 데이터를 수신하여 데이터 사이즈를 줄이고자 하는 경우 유용하게 사용할 수 있습니다. Format Object 명세는 아래와 같습니다.</p>
<div class="rdmd-html"><div style="margin-left: 20px;">
  <table class="custom-table">
    <thead>
      <tr>
        <th class="feature-col">필드명</th>
        <th class="feature-col">형식</th>
        <th class="feature-col">필수 여부</th>
        <th class="feature-col">설명</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td class="code-col">format</td>
        <td>String</td>
        <td>Required</td>
        <td>
          수신하고자 하는 데이터 포맷입니다. <code>DEFAULT</code>,<code>SIMPLE</code>,<code>JSON_LIST</code>,<code>SIMPLE_LIST</code> 중 하나를 입력할 수 있습니다.<br><br>
          <li><code>DEFAULT</code> : 기본 포맷. </li>
          <li><code>SIMPLE</code> : 간략한 포맷. 각 필드가 축약어 형태로 반환됩니다.</li>
          <li><code>JSON_LIST</code> : 리스트 포맷.</li>
          <li><code>SIMPLE_LIST</code> : 축약어 형태의 리스트 포맷.</li>
        </td>
      </tr>
    </tbody>
  </table>
</div></div>
<h3 class="heading heading-3 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="요청-예제"></div><div class="heading-text"><div id="section-요청-예제" class="heading-anchor_backwardsCompatibility"></div>요청 예제</div><a aria-label="Skip link to 요청 예제" class="heading-anchor-icon fa fa-anchor" href="#요청-예제"></a></h3>
<div class="CodeTabs CodeTabs_initial theme-light"><div class="CodeTabs-toolbar" role="tablist"><button aria-selected="true" class="CodeTabs_active" role="tab" type="button">단일 Ticker 스냅샷/실시간 스트림 조회 요청</button><button aria-selected="false" class="" role="tab" type="button">Trade, Orderbook 스냅샷/실시간 스트림 SIMPLE 포맷 조회 요청</button></div><div class="CodeTabs-inner" role="tabpanel"><pre><button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang-json theme-light" data-lang="json" name="단일 Ticker 스냅샷/실시간 스트림 조회 요청" tabindex="0"><div class="cm-s-neo" data-testid="SyntaxHighlighter">[
  {<span class="cm-property">"ticket"</span>:<span class="cm-string">"3e2c4a9f-f0a7-457f-945e-4b57bde9f1ec"</span>},	
  {<span class="cm-property">"type"</span>:<span class="cm-string">"ticker"</span>,<span class="cm-property">"codes"</span>:[<span class="cm-string">"KRW-BTC"</span>]}
]
</div></code></pre><pre><button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang-json theme-light" data-lang="json" name="Trade, Orderbook 스냅샷/실시간 스트림 SIMPLE 포맷 조회 요청" tabindex="0"><div class="cm-s-neo" data-testid="SyntaxHighlighter">[
  {<span class="cm-property">"ticket"</span>:<span class="cm-string">"9a65cd93-8786-4202-9b13-bd90e0c8b64b"</span>},
  {<span class="cm-property">"type"</span>:<span class="cm-string">"trade"</span>,<span class="cm-property">"codes"</span>:[<span class="cm-string">"KRW-BTC"</span>,<span class="cm-string">"BTC-BCH"</span>]},
	{<span class="cm-property">"type"</span>:<span class="cm-string">"orderbook"</span>,<span class="cm-property">"codes"</span>:[<span class="cm-string">"KRW-BTC"</span>,<span class="cm-string">"BTC-BCH"</span>]},
  {<span class="cm-property">"format"</span>:<span class="cm-string">"SIMPLE"</span>}
]
</div></code></pre></div></div>
<br>
<h2 class="heading heading-2 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="연결-관리"></div><div class="heading-text"><div id="section-연결-관리" class="heading-anchor_backwardsCompatibility"></div>연결 관리</div><a aria-label="Skip link to 연결 관리" class="heading-anchor-icon fa fa-anchor" href="#연결-관리"></a></h2>
<p>업비트 WebSocket 서버는 안정적인 연결 관리와 유지를 위한 <a target="_self" href="https://tools.ietf.org/html/rfc6455#section-5.5.2">PING/PONG Frame</a>을 지원합니다. </p>
<ul>
<li>WebSocket 서버는 기본적으로 아무런 데이터도 수신/발신 되지 않은 채 120초가 경과하면 Idle Timeout으로 WebSocket 연결을 종료합니다.</li>
<li>클라이언트는 서버로 주기적으로 PING Frame을 보내 자동 연결 종료를 방지하고 연결 상태를 확인할 수 있습니다. </li>
<li>대부분의 WebSocket 클라이언트 또는 라이브러리는 연결 유지를 위한 PING 함수 전송 기능이 내장되어 있으므로 사용중인 클라이언트의 사양을 확인하시기 바랍니다.</li>
<li>PING Frame 요청을 보내는 별도의 구현이 어려운 경우, "PING" 메세지를 송신하여 연결을 유지할 수 있습니다. 연결이 정상적으로 유지되고 있는 경우, 아래와 같이 서버는 클라이언트에게 10초 간격으로  <button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang- theme-light" data-lang="" name="" tabindex="0"><span class="cm-s-neo" data-testid="SyntaxHighlighter">UP</span></code> 상태 메시지를 전송합니다.</li>
</ul>
<div class="CodeTabs CodeTabs_initial theme-light"><div class="CodeTabs-toolbar" role="tablist"><button aria-selected="true" class="CodeTabs_active" role="tab" type="button">Shell</button></div><div class="CodeTabs-inner" role="tabpanel"><pre><button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang-shell theme-light" data-lang="shell" name="" tabindex="0"><div class="cm-s-neo" data-testid="SyntaxHighlighter"><span class="cm-def">$ telsocket</span> <span class="cm-attribute">-url</span> wss://api.upbit.com/websocket/v1
Connected!
PING
{<span class="cm-string">"status"</span>:<span class="cm-string">"UP"</span>}
{<span class="cm-string">"status"</span>:<span class="cm-string">"UP"</span>}
{<span class="cm-string">"status"</span>:<span class="cm-string">"UP"</span>}
...
</div></code></pre></div></div>
<br>
<h2 class="heading heading-2 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="압축"></div><div class="heading-text"><div id="section-압축" class="heading-anchor_backwardsCompatibility"></div>압축</div><a aria-label="Skip link to 압축" class="heading-anchor-icon fa fa-anchor" href="#압축"></a></h2>
<p>업비트 WebSocket 서버는 더 빠르고 효율적인 데이터 전송을 위해 <a target="_self" href="https://tools.ietf.org/html/rfc7692">압축(Compression)</a>  기능을 제공합니다. </p>
<ul>
<li>사용중인 WebSocket 클라이언트 또는 라이브러리에서 압축 옵션을 지원하는 경우, 해당 옵션을 활성화하여 압축 형식으로 데이터를 주고 받을 수 있습니다. </li>
<li>전송 구간이 종료되면 압축 데이터는 클라이언트 또는 라이브러리에 의해 압축 해제되어 제공되므로, 사용자는 옵션의 사용 여부와 상관 없이 Raw 데이터를 수신하여 사용할 수 있습니다. 따라서 별도의 압축 관련 구현은 요구되지 않습니다.</li>
</ul>
<br>
<h2 class="heading heading-2 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="연결-및-요청-테스트"></div><div class="heading-text"><div id="section-연결-및-요청-테스트" class="heading-anchor_backwardsCompatibility"></div>연결 및 요청 테스트</div><a aria-label="Skip link to 연결 및 요청 테스트" class="heading-anchor-icon fa fa-anchor" href="#연결-및-요청-테스트"></a></h2>
<p>WebSocket 클라이언트를 활용하여 간단히 업비트 WebSocket 데이터 수신을 테스트해볼 수 있습니다. 널리 알려진 wscat과 telsocket 클라이언트를 활용한 예제를 제공합니다. 둘 중 하나의 클라이언트를 설치한 뒤, 연결 명령어를 아래와 같이 실행할 수 있습니다.</p>
<div class="rdmd-html"><div class="callout-section">
  <div class="callout-title">
    <i class="fa-solid fa-circle-exclamation"></i> Node.js 설치 안내
    </div>
    이 예제는 macOS, Linux뿐 아니라 Windows 환경(명령 프롬프트 또는 PowerShell)에서도 사용 가능합니다. 단, Node.js가 설치되어 있어야 하며, npm 명령이 정상적으로 동작해야 합니다.
</div></div>
<br>
<div class="CodeTabs CodeTabs_initial theme-light"><div class="CodeTabs-toolbar" role="tablist"><button aria-selected="true" class="CodeTabs_active" role="tab" type="button">Shell - wscat 사용 예제</button><button aria-selected="false" class="" role="tab" type="button">Shell - telsocket 사용 예제</button></div><div class="CodeTabs-inner" role="tabpanel"><pre><button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang-shell theme-light" data-lang="shell" name="Shell - wscat 사용 예제" tabindex="0"><div class="cm-s-neo" data-testid="SyntaxHighlighter"><span class="cm-def">$ npm</span> install <span class="cm-attribute">-g</span> wscat
<span class="cm-def">$ wscat</span> <span class="cm-attribute">-c</span> wss://api.upbit.com/websocket/v1
connected (press CTRL<span class="cm-operator">+</span>C to quit)
</div></code></pre><pre><button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang-shell theme-light" data-lang="shell" name="Shell - telsocket 사용 예제" tabindex="0"><div class="cm-s-neo" data-testid="SyntaxHighlighter"><span class="cm-def">$ telsocket</span> <span class="cm-attribute">-url</span> wss://api.upbit.com/websocket/v1
Connected!
</div></code></pre></div></div>
<br>
<p>연결이 성공적으로 완료되었다면, 아래와 같이 요청 메세지를 전송하여 KRW-BTC 페어의 현재가 실시간 스트림을 구독할 수 있습니다.</p>
<div class="CodeTabs CodeTabs_initial theme-light"><div class="CodeTabs-toolbar" role="tablist"><button aria-selected="true" class="CodeTabs_active" role="tab" type="button">Shell</button></div><div class="CodeTabs-inner" role="tabpanel"><pre><button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang-shell theme-light" data-lang="shell" name="" tabindex="0"><div class="cm-s-neo" data-testid="SyntaxHighlighter"><span class="cm-def">$ telsocket</span> <span class="cm-attribute">-url</span> wss://api.upbit.com/websocket/v1
Connected!
[{<span class="cm-string">"ticket"</span>:<span class="cm-string">"test"</span>},{<span class="cm-string">"type"</span>:<span class="cm-string">"ticker"</span>,<span class="cm-string">"codes"</span>:[<span class="cm-string">"KRW-BTC"</span>]}]
{<span class="cm-string">"market"</span>:<span class="cm-string">"KRW-BTC"</span>,<span class="cm-string">"opening_price"</span>:8450000.00000000,<span class="cm-string">"high_price"</span>:8679000.00000000,<span class="cm-string">"low_price"</span>:8445000.00000000,<span class="cm-string">"trade_price"</span>:8629000.0,<span class="cm-string">"prev_closing_price"</span>:8450000.00000000,<span class="cm-string">"acc_trade_price"</span>:105514711074.18726000,<span class="cm-string">"change"</span>:<span class="cm-string">"RISE"</span>,<span class="cm-string">"change_price"</span>:179000.00000000,<span class="cm-string">"signed_change_price"</span>:179000.00000000,<span class="cm-string">"change_rate"</span>:0.0211834320,<span class="cm-string">"signed_change_rate"</span>:0.0211834320,<span class="cm-string">"ask_bid"</span>:<span class="cm-string">"ASK"</span>,<span class="cm-string">"trade_volume"</span>:0.0105675,<span class="cm-string">"acc_trade_volume"</span>:12312.36058857,<span class="cm-string">"trade_date"</span>:<span class="cm-string">"20180418"</span>,<span class="cm-string">"trade_time"</span>:<span class="cm-string">"100729"</span>,<span class="cm-string">"trade_timestamp"</span>:1524046049000,<span class="cm-string">"acc_ask_volume"</span>:5703.42273172,<span class="cm-string">"acc_bid_volume"</span>:6608.93785685,<span class="cm-string">"highest_52_week_price"</span>:28885000.00000000,<span class="cm-string">"highest_52_week_date"</span>:<span class="cm-string">"2018-01-06"</span>,<span class="cm-string">"lowest_52_week_price"</span>:3286000.00000000,<span class="cm-string">"lowest_52_week_date"</span>:<span class="cm-string">"2017-09-15"</span>,<span class="cm-string">"trade_status"</span>:<span class="cm-string">"ACTIVE"</span>,<span class="cm-string">"market_state"</span>:<span class="cm-string">"ACTIVE"</span>,<span class="cm-string">"market_state_for_ios"</span>:<span class="cm-string">"ACTIVE"</span>,<span class="cm-string">"is_trading_suspended"</span>:false,<span class="cm-string">"delisting_date"</span>:null,<span class="cm-string">"market_warning"</span>:<span class="cm-string">"NONE"</span>,<span class="cm-string">"timestamp"</span>:1524046049766,<span class="cm-string">"acc_trade_price_24h"</span>:55330325803.78210000,<span class="cm-string">"acc_trade_volume_24h"</span>:6448.96200341}
 {<span class="cm-string">"market"</span>:<span class="cm-string">"KRW-BTC"</span>,<span class="cm-string">"opening_price"</span>:8450000.00000000,<span class="cm-string">"high_price"</span>:8679000.00000000,<span class="cm-string">"low_price"</span>:8445000.00000000,<span class="cm-string">"trade_price"</span>:8629000.0,<span class="cm-string">"prev_closing_price"</span>:8450000.00000000,<span class="cm-string">"acc_trade_price"</span>:105515441503.850220000,<span class="cm-string">"change"</span>:<span class="cm-string">"RISE"</span>,<span class="cm-string">"change_price"</span>:179000.00000000,<span class="cm-string">"signed_change_price"</span>:179000.00000000,<span class="cm-string">"change_rate"</span>:0.0211834320,<span class="cm-string">"signed_change_rate"</span>:0.0211834320,<span class="cm-string">"ask_bid"</span>:<span class="cm-string">"ASK"</span>,<span class="cm-string">"trade_volume"</span>:0.08464824,<span class="cm-string">"acc_trade_volume"</span>:12312.44523681,<span class="cm-string">"trade_date"</span>:<span class="cm-string">"20180418"</span>,<span class="cm-string">"trade_time"</span>:<span class="cm-string">"100730"</span>,<span class="cm-string">"trade_timestamp"</span>:1524046050000,<span class="cm-string">"acc_ask_volume"</span>:5703.50737996,<span class="cm-string">"acc_bid_volume"</span>:6608.93785685,<span class="cm-string">"highest_52_week_price"</span>:28885000.00000000,<span class="cm-string">"highest_52_week_date"</span>:<span class="cm-string">"2018-01-06"</span>,<span class="cm-string">"lowest_52_week_price"</span>:3286000.00000000,<span class="cm-string">"lowest_52_week_date"</span>:<span class="cm-string">"2017-09-15"</span>,<span class="cm-string">"trade_status"</span>:<span class="cm-string">"ACTIVE"</span>,<span class="cm-string">"market_state"</span>:<span class="cm-string">"ACTIVE"</span>,<span class="cm-string">"market_state_for_ios"</span>:<span class="cm-string">"ACTIVE"</span>,<span class="cm-string">"is_trading_suspended"</span>:false,<span class="cm-string">"delisting_date"</span>:null,<span class="cm-string">"market_warning"</span>:<span class="cm-string">"NONE"</span>,<span class="cm-string">"timestamp"</span>:1524046050758,<span class="cm-string">"acc_trade_price_24h"</span>:55330325803.78210000,<span class="cm-string">"acc_trade_volume_24h"</span>:6448.96200341}
...
</div></code></pre></div></div>
<br>
<p>특별히 스냅샷만, 혹은 실시간 정보만 받겠다고 명시하지 않았기 때문에 맨 처음 스냅샷 정보가 내려오고 뒤를 이어 실시간 정보를 계속해서 수신할 수 있습니다. 만약 여러 페어의 정보를 동시에 수신하고 싶은 경우 codes 필드에 페어 코드들을 쉼표(,)으로 구분하여 명시합니다.</p>
<br>
<h2 class="heading heading-2 header-scroll" align=""><div class="heading-anchor anchor waypoint" id="요청-예시"></div><div class="heading-text"><div id="section-요청-예시" class="heading-anchor_backwardsCompatibility"></div>요청 예시</div><a aria-label="Skip link to 요청 예시" class="heading-anchor-icon fa fa-anchor" href="#요청-예시"></a></h2>
<p>원화-비트코인(KRW-BTC) 마켓과 비트코인-비트코인캐시(KRW-BCH) 마켓의 실시간 체결정보만을 간소화된 포맷(SIMPLE)으로 수신하고 싶은 경우 다음과 같이 요청할 수 있습니다.</p>
<div class="CodeTabs CodeTabs_initial theme-light"><div class="CodeTabs-toolbar" role="tablist"><button aria-selected="true" class="CodeTabs_active" role="tab" type="button">SIMPLE</button><button aria-selected="false" class="" role="tab" type="button">JSON_LIST</button><button aria-selected="false" class="" role="tab" type="button">SIMPLE_LIST</button></div><div class="CodeTabs-inner" role="tabpanel"><pre><button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang-text theme-light" data-lang="text" name="SIMPLE" tabindex="0"><div class="cm-s-neo" data-testid="SyntaxHighlighter">$ telsocket -url wss://api.upbit.com/websocket/v1
Connected!

[{"ticket":"test"},{"type":"trade","codes":["KRW-BTC","BTC-BCH"]},{"format":"SIMPLE"}]
{"mk":"KRW-BTC","tms":1523531768829,"td":"2018-04-12","ttm":"11:16:03","ttms":1523531763000,"tp":7691000.0,"tv":0.00996719,"ab":"BID","pcp":7429000.00000000,"c":"RISE","cp":262000.00000000,"sid":1523531768829000,"st":"SNAPSHOT"}
 {"mk":"BTC-BCH","tms":1523531745481,"td":"2018-04-12","ttm":"11:15:48","ttms":1523531748370,"tp":0.09601999,"tv":0.18711789,"ab":"BID","pcp":0.09618000,"c":"FALL","cp":0.00016001,"sid":15235317454810000,"st":"SNAPSHOT"}
 {"mk":"KRW-BTC","tms":1523531769250,"td":"2018-04-12","ttm":"11:16:04","ttms":1523531764000,"tp":7691000.0,"tv":0.07580113,"ab":"BID","pcp":7429000.00000000,"c":"RISE","cp":262000.00000000,"sid":1523531769250000,"st":"REALTIME"}
 ...
</div></code></pre><pre><button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang-Text theme-light" data-lang="Text" name="JSON_LIST" tabindex="0"><div class="cm-s-neo" data-testid="SyntaxHighlighter">$ telsocket -url wss://api.upbit.com/websocket/v1
Connected!

[{"ticket":"test"}, {"type": "orderbook", "codes": ["KRW-BTC", "KRW-ETH", "KRW-XRP"], {"format":"JSON_LIST"}]

[
  {
    "type": "orderbook",
    "code": "KRW-BTC",
    "timestamp": 1751854223422,
    "total_ask_size": 5.62766605,
    "total_bid_size": 2.05887046,
    "orderbook_units": [
      {
        "ask_price": 148961000.0,
        "bid_price": 148960000.0,
        "ask_size": 0.07029618,
        "bid_size": 0.03754714
      },
      ...
      {
        "ask_price": 3123.0,
        "bid_price": 3064.0,
        "ask_size": 27866.74745758,
        "bid_size": 74293.14839192
      }
    ],
    "stream_type": "SNAPSHOT",
    "level": 0
  }
]
</div></code></pre><pre><button aria-label="Copy Code" class="rdmd-code-copy fa"></button><code class="rdmd-code lang-Text theme-light" data-lang="Text" name="SIMPLE_LIST" tabindex="0"><div class="cm-s-neo" data-testid="SyntaxHighlighter">$ telsocket -url wss://api.upbit.com/websocket/v1
Connected!

[{"ticket":"test"}, {"type": "orderbook", "codes": ["KRW-BTC", "KRW-ETH", "KRW-XRP"], {"format":"SIMPLE_LIST"}]

[
  {
    "ty": "orderbook",
    "cd": "KRW-BTC",
    "tms": 1751854413122,
    "tas": 6.24428096,
    "tbs": 1.87774193,
    "obu": [
      {
        "ap": 149061000,
        "bp": 149054000,
        "as": 0.02035833,
        "bs": 0.03354488
      },
      {
        "ap": 149062000,
        "bp": 149018000,
        "as": 0.01108025,
        "bs": 0.01176719
      },
      {
        "ap": 149063000,
        "bp": 149017000,
        "as": 0.00409224,
        "bs": 0.00670897
...
    "lv": 0
  }
]
</div></code></pre></div></div>
<p>이 외에도 아래와 같은 요청 예시를 소개하오니, 요청 형식 확인 및 사용에 참고하시기 바랍니다. </p>
<ul>
<li>KRW-BTC, BTC-XRP 페어의 실시간 체결 스트림 구독<br>
[{"ticket":"UNIQUE_TICKET"},{"type":"trade","codes":["KRW-BTC","BTC-XRP"]}]</li>
<li>KRW-BTC, BTC-XRP 페어의 실시간 호가 스트림 구독<br>
[{"ticket":"UNIQUE_TICKET"},{"type":"orderbook","codes":["KRW-BTC","BTC-XRP"]}]</li>
<li>KRW-BTC 페어의 1~3호가, BTC-XRP 페어의 실시간 1~5호가 스트림 구독<br>
[{"ticket":"UNIQUE_TICKET"},{"type":"orderbook","codes":["KRW-BTC.3","BTC-XRP.5"]}]</li>
<li>KRW-BTC 페어의 체결 정보, KRW-ETH 페어의 실시간 호가 스트림 구독<br>
[{"ticket":"UNIQUE_TICKET"},{"type":"trade","codes":["KRW-BTC"]},{"type":"orderbook","codes":["KRW-ETH"]}]</li>
<li>KRW-BTC 페어의 체결, KRW-ETH 페어의 호가, KRW-EOS 페어의 현재가 스트림 구독<br>
[{"ticket":"UNIQUE_TICKET"},{"type":"trade","codes":["KRW-BTC"]},{"type":"orderbook","codes":["KRW-ETH"]},{"type":"ticker", "codes":["KRW-EOS"]}]</li>
</ul></div><div class="Footer-desktop1Hf-2fUBeoe2"><div class="UpdatedAt"><p class="DateLine "><i class="icon icon-watch"></i>Updated 13 days ago </p></div><hr class="NextStepsDivider"><nav aria-label="Pagination Controls" class="PaginationControlsjDYuqu8pBMUy rm-Pagination"><a class="PaginationControls-link254uPEbaP92i PaginationControls-link_left1G58BmNHDbVm" aria-label="Previous Page: REST API 사용 및 에러 안내" href="/kr/reference/rest-api-guide"><span class="PaginationControls-iconZbaZ3tgyhNmI icon-arrow-left2"></span><div class="PaginationControls-text3qEXHZU00znD PaginationControls-text_left3wBkn4C9R0W_">REST API 사용 및 에러 안내</div></a><a class="PaginationControls-link254uPEbaP92i PaginationControls-link_right5lsfuICZqXYk" aria-label="Next Page: 페어(Trading Pairs)" href="/kr/reference/페어trading-pairs"><div class="PaginationControls-text3qEXHZU00znD PaginationControls-text_right3EIfWubgRVVP">페어(Trading Pairs)</div><span class="PaginationControls-iconZbaZ3tgyhNmI icon-arrow-right2"></span></a></nav><div class="rm-PageThumbs PageThumbs"><div class="PageThumbs-helpful">Did this page help you?<div class="PageThumbs-cta"><div class="Dropdown Dropdown_closed" data-testid="dropdown-container"><button aria-label="Yes, this page helped me" aria-haspopup="dialog" class="Button Button_sm PageThumbs-button Dropdown-toggle Button_secondary Button_secondary_text" type="button" aria-expanded="false"><i class="icon icon-thumbs-up-2"></i><span>Yes</span></button></div><div class="Dropdown Dropdown_closed" data-testid="dropdown-container"><button aria-label="No, this page did not help me" aria-haspopup="dialog" class="Button Button_sm PageThumbs-button Dropdown-toggle Button_secondary Button_secondary_text" type="button" aria-expanded="false"><i class="icon icon-thumbs-down1"></i><span>No</span></button></div></div></div></div></div></article>