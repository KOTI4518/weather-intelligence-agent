# weather-intelligence-agent
weather intelligence agent
Agent 01: Weather Intelligence Agent and implement it as a standalone, production-oriented module within AgriMind AI.

This is a good first agent because weather intelligence is useful independently and will later provide inputs to the Soil, Irrigation, Crop Health, Pest Monitoring, Drone and Harvest Planning agents.

We'll build it in stages, starting with a working weather API integration and database, then adding forecasting, agricultural interpretation and Google ADK.
1. Weather Intelligence Agent — project definition
Implementation project 01
Agent name: weather_intelligence_agent

Objective: Collect weather observations and forecasts, interpret their impact on agricultural activities, detect weather risks and provide evidence-backed recommendations.




15









What should this agent do?
Capability	Example
Current weather	Current temperature, humidity and wind
Weather forecast	Next 24 hours and next 7 days
Rainfall intelligence	Expected rainfall and rain probability
Temperature risk	Heat and cold stress alerts
Wind intelligence	Identify potentially unsuitable spraying conditions
Humidity intelligence	Identify conditions that may increase certain disease risks
Irrigation intelligence	Provide weather inputs for irrigation planning
Weather alerts	Detect unusual or potentially hazardous conditions
Historical analysis	Compare today's weather with historical observations
Agricultural advisory	Explain possible effects on crops and farm operations
Important: The agent should provide weather-based risk indicators, not definitive crop-disease diagnoses or autonomous spraying decisions.
2. Architecture
We'll use Google ADK as the agent framework, Python for weather processing, FastAPI for integration and PostgreSQL for persistence.
#chatgpt-mermaid-_r_2su_{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;fill:rgb(13, 13, 13);}@keyframes edge-animation-frame{from{stroke-dashoffset:0;}}@keyframes dash{to{stroke-dashoffset:0;}}#chatgpt-mermaid-_r_2su_ .edge-animation-slow{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 50s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_2su_ .edge-animation-fast{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 20s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_2su_ .error-icon{fill:rgb(243, 243, 243);}#chatgpt-mermaid-_r_2su_ .error-text{fill:rgb(13, 13, 13);stroke:rgb(13, 13, 13);}#chatgpt-mermaid-_r_2su_ .edge-thickness-normal{stroke-width:1px;}#chatgpt-mermaid-_r_2su_ .edge-thickness-thick{stroke-width:3.5px;}#chatgpt-mermaid-_r_2su_ .edge-pattern-solid{stroke-dasharray:0;}#chatgpt-mermaid-_r_2su_ .edge-thickness-invisible{stroke-width:0;fill:none;}#chatgpt-mermaid-_r_2su_ .edge-pattern-dashed{stroke-dasharray:3;}#chatgpt-mermaid-_r_2su_ .edge-pattern-dotted{stroke-dasharray:2;}#chatgpt-mermaid-_r_2su_ .marker{fill:rgb(143, 143, 143);stroke:rgb(143, 143, 143);}#chatgpt-mermaid-_r_2su_ .marker.cross{stroke:rgb(143, 143, 143);}#chatgpt-mermaid-_r_2su_ svg{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;}#chatgpt-mermaid-_r_2su_ p{margin:0;}#chatgpt-mermaid-_r_2su_ .label{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";color:rgb(13, 13, 13);}#chatgpt-mermaid-_r_2su_ .cluster-label text{fill:rgb(13, 13, 13);}#chatgpt-mermaid-_r_2su_ .cluster-label span{color:rgb(13, 13, 13);}#chatgpt-mermaid-_r_2su_ .cluster-label span p{background-color:transparent;}#chatgpt-mermaid-_r_2su_ .label text,#chatgpt-mermaid-_r_2su_ span{fill:rgb(13, 13, 13);color:rgb(13, 13, 13);}#chatgpt-mermaid-_r_2su_ .node rect,#chatgpt-mermaid-_r_2su_ .node circle,#chatgpt-mermaid-_r_2su_ .node ellipse,#chatgpt-mermaid-_r_2su_ .node polygon,#chatgpt-mermaid-_r_2su_ .node path{fill:rgb(222, 234, 251);stroke:rgb(83, 154, 248);stroke-width:1px;}#chatgpt-mermaid-_r_2su_ .rough-node .label text,#chatgpt-mermaid-_r_2su_ .node .label text,#chatgpt-mermaid-_r_2su_ .image-shape .label,#chatgpt-mermaid-_r_2su_ .icon-shape .label{text-anchor:middle;}#chatgpt-mermaid-_r_2su_ .node .katex path{fill:#000;stroke:#000;stroke-width:1px;}#chatgpt-mermaid-_r_2su_ .rough-node .label,#chatgpt-mermaid-_r_2su_ .node .label,#chatgpt-mermaid-_r_2su_ .image-shape .label,#chatgpt-mermaid-_r_2su_ .icon-shape .label{text-align:center;}#chatgpt-mermaid-_r_2su_ .node.clickable{cursor:pointer;}#chatgpt-mermaid-_r_2su_ .root .anchor path{fill:rgb(143, 143, 143)!important;stroke-width:0;stroke:rgb(143, 143, 143);}#chatgpt-mermaid-_r_2su_ .arrowheadPath{fill:rgb(143, 143, 143);}#chatgpt-mermaid-_r_2su_ .edgePath .path{stroke:rgb(143, 143, 143);stroke-width:1px;}#chatgpt-mermaid-_r_2su_ .flowchart-link{stroke:rgb(143, 143, 143);fill:none;}#chatgpt-mermaid-_r_2su_ .edgeLabel{background-color:rgb(252, 252, 252);text-align:center;}#chatgpt-mermaid-_r_2su_ .edgeLabel p{background-color:rgb(252, 252, 252);}#chatgpt-mermaid-_r_2su_ .edgeLabel rect{opacity:0.5;background-color:rgb(252, 252, 252);fill:rgb(252, 252, 252);}#chatgpt-mermaid-_r_2su_ .labelBkg{background-color:rgba(252, 252, 252, 0.5);}#chatgpt-mermaid-_r_2su_ .cluster rect{fill:rgb(243, 243, 243);stroke:rgba(0, 0, 0, 0.1);stroke-width:1px;}#chatgpt-mermaid-_r_2su_ .cluster text{fill:rgb(13, 13, 13);}#chatgpt-mermaid-_r_2su_ .cluster span{color:rgb(13, 13, 13);}#chatgpt-mermaid-_r_2su_ div.mermaidTooltip{position:absolute;text-align:center;max-width:200px;padding:2px;font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:12px;background:rgb(243, 243, 243);border:1px solid rgba(0, 0, 0, 0.1);border-radius:2px;pointer-events:none;z-index:100;}#chatgpt-mermaid-_r_2su_ .flowchartTitleText{text-anchor:middle;font-size:18px;fill:rgb(13, 13, 13);}#chatgpt-mermaid-_r_2su_ rect.text{fill:none;stroke-width:0;}#chatgpt-mermaid-_r_2su_ .icon-shape,#chatgpt-mermaid-_r_2su_ .image-shape{background-color:rgb(252, 252, 252);text-align:center;}#chatgpt-mermaid-_r_2su_ .icon-shape p,#chatgpt-mermaid-_r_2su_ .image-shape p{background-color:rgb(252, 252, 252);padding:2px;}#chatgpt-mermaid-_r_2su_ .icon-shape .label rect,#chatgpt-mermaid-_r_2su_ .image-shape .label rect{opacity:0.5;background-color:rgb(252, 252, 252);fill:rgb(252, 252, 252);}#chatgpt-mermaid-_r_2su_ .label-icon{display:inline-block;height:1em;overflow:visible;vertical-align:-0.125em;}#chatgpt-mermaid-_r_2su_ .node .label-icon path{fill:currentColor;stroke:revert;stroke-width:revert;}#chatgpt-mermaid-_r_2su_ .node .neo-node{stroke:rgb(83, 154, 248);}#chatgpt-mermaid-_r_2su_ [data-look="neo"].node rect,#chatgpt-mermaid-_r_2su_ [data-look="neo"].cluster rect,#chatgpt-mermaid-_r_2su_ [data-look="neo"].node polygon{stroke:url(#chatgpt-mermaid-_r_2su_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_2su_ [data-look="neo"].swimlane.cluster rect{filter:none;}#chatgpt-mermaid-_r_2su_ [data-look="neo"].node path{stroke:url(#chatgpt-mermaid-_r_2su_-gradient);stroke-width:1px;}#chatgpt-mermaid-_r_2su_ [data-look="neo"].node .outer-path{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_2su_ [data-look="neo"].node .neo-line path{stroke:rgb(83, 154, 248);filter:none;}#chatgpt-mermaid-_r_2su_ [data-look="neo"].node circle{stroke:url(#chatgpt-mermaid-_r_2su_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_2su_ [data-look="neo"].node circle .state-start{fill:#000000;}#chatgpt-mermaid-_r_2su_ [data-look="neo"].icon-shape .icon{fill:url(#chatgpt-mermaid-_r_2su_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_2su_ [data-look="neo"].icon-shape .icon-neo path{stroke:url(#chatgpt-mermaid-_r_2su_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_2su_ .node text{font-size:14px;font-weight:600;letter-spacing:normal;fill:rgb(0, 79, 153);}#chatgpt-mermaid-_r_2su_ .edgeLabels text{font-size:13px;font-weight:600;letter-spacing:-0.08px;fill:rgb(0, 79, 153);}#chatgpt-mermaid-_r_2su_ .node tspan[font-weight="normal"],#chatgpt-mermaid-_r_2su_ .edgeLabels tspan[font-weight="normal"]{font-weight:600;}#chatgpt-mermaid-_r_2su_ .edgeLabel .label rect{opacity:1;rx:13px;ry:13px;fill:rgb(245, 250, 255);stroke:rgb(206, 219, 229);stroke-width:1px;}#chatgpt-mermaid-_r_2su_ .node rect,#chatgpt-mermaid-_r_2su_ .node circle,#chatgpt-mermaid-_r_2su_ .node ellipse,#chatgpt-mermaid-_r_2su_ .node polygon,#chatgpt-mermaid-_r_2su_ .node path{fill:rgb(229, 243, 255);stroke:rgba(0, 0, 0, 0.1);stroke-width:1px;}#chatgpt-mermaid-_r_2su_ .node rect{rx:16px;ry:16px;}#chatgpt-mermaid-_r_2su_ .mermaid-decision .label-container{fill:rgb(245, 250, 255);stroke:rgb(206, 219, 229);stroke-dasharray:2,2;}#chatgpt-mermaid-_r_2su_ .edgePaths .flowchart-link{stroke:rgb(143, 143, 143);stroke-width:1px;stroke-linecap:round;stroke-linejoin:round;}#chatgpt-mermaid-_r_2su_ .marker{fill:rgb(143, 143, 143);stroke:rgb(143, 143, 143);}#chatgpt-mermaid-_r_2su_ :root{--mermaid-font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";}Farmer / ApplicationFastAPIWeather Intelligence AgentCurrent Weather ToolForecast ToolHistorical Weather ToolWeather Risk Analysis ToolAgriculture Advisory ToolWeather API ProviderPostgreSQLPython Weather Rules EngineWeather Data NormalizationStructured Weather Report





Separation of responsibilities
- Weather API provider: Supplies observations and forecasts.
- Python service: Validates, normalizes and stores weather data.
- Rules engine: Calculates weather-related agricultural risks.
- ADK agent: Understands user questions, selects tools and explains results.
- FastAPI: Exposes the functionality to other agents and applications.
This separation will make it possible to change weather providers without rewriting the agent.
3. Technology selection
For the first version, use this stack:
Component	Technology	Purpose
Weather provider	Open-Meteo	Current weather and forecast
Programming	Python 3.12	Weather processing
Agent framework	Google ADK	Agent reasoning and tool calling
Backend	FastAPI	REST APIs
Database	PostgreSQL	Weather history
Data validation	Pydantic	Validate API responses
HTTP client	HTTPX	External API communication
Visualization	Grafana	Weather dashboards
Testing	Pytest	Unit and integration tests
Why Open-Meteo?
It is a good starting provider because it supports current conditions, hourly and daily forecasts, and historical weather data. Its free API requires no API key for non-commercial use, with a stated limit of 10,000 calls per day. Attribution is required. For commercial deployment, review its commercial licensing options. 
Open Meteo+2


Useful references:
- Open-Meteo API documentation
- Open-Meteo pricing and commercial usage
- Google ADK Python tool development
4. Weather data requirements
Our agent should collect the following variables.
Category	Parameters	Agricultural application
Temperature	Current, min, max, apparent	Heat/cold stress assessment
Humidity	Relative humidity, dew point	Disease-risk indicators
Rainfall	Rain, showers, precipitation probability	Irrigation planning
Wind	Speed, direction, gusts	Spraying and drone suitability
Solar	Shortwave radiation, sunshine	Crop growth and ET estimates
Evapotranspiration	Reference ET (ET₀)	Crop water planning
Soil	Modelled soil temperature/moisture	Additional environmental context
Weather alerts	Thunderstorm and other risk indicators where available	Operational safety
We will distinguish actual field sensor readings from modelled weather-provider values. For example, modelled soil moisture is not a replacement for a calibrated soil-moisture sensor.
