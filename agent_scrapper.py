import os

from decouple import config

from langchain.agents import AgentType, initialize_agent
from langchain_community.agent_toolkits import PlayWrightBrowserToolkit
from langchain_community.tools.playwright.utils import create_sync_playwright_browser
from langchain_openai import ChatOpenAI


os.environ['OPENAI_API_KEY'] = config('OPENAI_API_KEY')

if __name__ == '__main__':
    llm = ChatOpenAI(
        model='gpt-4o-mini',
        temperature=0,
    )

    browser = create_sync_playwright_browser()
    toolkit = PlayWrightBrowserToolkit.from_browser(sync_browser=browser)
    tools = toolkit.get_tools()

    agent_chain = initialize_agent(
        tools,
        llm,
        agent=AgentType.STRUCTURED_CHAT_ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,
    )

    result = agent_chain.invoke(
        input='''Preciso capturar os 10 primeiros dados da tabela do site https://poolfish.xyz/pools?chain=8453&duration=30 que possui as seguintes colunas: 'Pool', 'Dex / Chain', 'Fee APY', 'Risk', 
        'Price Volatility 30d', 'TVL', '30d Fees', 'Volume 30d'. Quero que o resultado seja uma tabela com as colunas acima, exceto a coluna 'Dex / Chain', pois o dado da coluna é um símbolo.
        ''',
    )
    # result = agent_chain.invoke(
    #     input='liste as ofertas do dia da https://www.amazon.com.br/',
    # )
    print(result.get('output'))