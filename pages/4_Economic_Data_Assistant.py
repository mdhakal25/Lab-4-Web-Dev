# Lab 4: Agent page
# TODO: Rename this file to fit your page. Keep the number at the front.
#
# Your chatbot again, but now the agent can call your own Python functions as tools
# (see "Giving Your Agent Tools" on Canvas).
# It should:
#   - include at least 2 data-processing functions for your API, written by you, with type
#     hints and docstrings (the agent reads these to decide when to use each tool)
#   - include at least 2 extra tools, which you may build with help from AI. Base these tools
#     on the "cool things to do" in your Dream Project Plan (see "Building Tools for Your Plan" on Canvas)
#   - leave a comment on each tool, and any other code, that AI helped you write
#   - give your tools to a Pydantic AI Agent with tools=[...]
#   - use Streamlit's chat elements, remember the conversation, and use try/except
#   - show what the agent did: which tools it called, and a display of their results
#     (see "Displaying What the Agent Does" on Canvas)


import requests
import streamlit as st
from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider



# Your tools go here (You must define your tools before your agent!):

def get_economic_data(
    country_code: str,
    indicator_code: str,
    start_year: int,
    end_year: int
) -> list:
    """Retrieve economic indicator data for a country from the World Bank.

    Args:
        country_code: Three-letter country code, such as 'BRA'.
        indicator_code: World Bank indicator code, such as 'NY.GDP.MKTP.KD.ZG'.
        start_year: First year of the requested time period.
        end_year: Last year of the requested time period.
    """

    url = f"https://api.worldbank.org/v2/country/{country_code}/indicator/{indicator_code}"

    params = {
        "format": "json",
        "date": f"{start_year}:{end_year}",
        "per_page": 100
    }

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        if not isinstance(data, list) or len(data) < 2:
            return []

        if not isinstance(data[1], list):
            return []

        results = []

        for entry in data[1]:
            if entry["value"] is not None:
                results.append({
                    "year": int(entry["date"]),
                    "value": entry["value"]
                })

        results.reverse()

        return results

    except (requests.RequestException, ValueError, KeyError, TypeError):
        return []


def calculate_average(
    economic_data: list,
    indicator_name: str
) -> dict:
    """Calculate the average value of an economic indicator.

    Args:
        economic_data: List of yearly economic observations.
        indicator_name: Name of the economic indicator.
    """

    if not economic_data:
        return {
            "indicator": indicator_name,
            "average": None,
            "number_of_years": 0
        }

    values = []

    for entry in economic_data:
        if entry["value"] is not None:
            values.append(entry["value"])

    if len(values) == 0:
        return {
            "indicator": indicator_name,
            "average": None,
            "number_of_years": 0
        }

    average = sum(values) / len(values)

    return {
        "indicator": indicator_name,
        "average": round(average, 2),
        "number_of_years": len(values)
    }

# AI assistance was used to help develop this tool.
def analyze_population_gdp(
    country_codes: list[str],
    start_year: int,
    end_year: int
) -> dict:
    """Analyze the relationship between population growth and GDP growth
    for multiple countries using World Bank data.

    Args:
        country_codes: List of three-letter country codes, such as
            ['BRA', 'IND', 'USA'].
        start_year: First year of the analysis.
        end_year: Last year of the analysis.
    """

    results = {}

    for country_code in country_codes:

        # Retrieve GDP growth and population growth data
        gdp_data = get_economic_data(
            country_code,
            "NY.GDP.MKTP.KD.ZG",
            start_year,
            end_year
        )

        population_data = get_economic_data(
            country_code,
            "SP.POP.GROW",
            start_year,
            end_year
        )

        # Match the two indicators by year
        population_by_year = {
            entry["year"]: entry["value"]
            for entry in population_data
        }

        matched_data = []

        for entry in gdp_data:
            year = entry["year"]

            if year in population_by_year and population_by_year[year] is not None:
                matched_data.append({
                    "year": year,
                    "gdp_growth": entry["value"],
                    "population_growth": population_by_year[year]
                })

        # Calculate correlation when enough data is available
        if len(matched_data) >= 2:
            gdp_values = [
                entry["gdp_growth"] for entry in matched_data
            ]

            population_values = [
                entry["population_growth"] for entry in matched_data
            ]

            try:
                from statistics import correlation

                correlation_value = correlation(
                    population_values,
                    gdp_values
                )

                correlation_value = round(correlation_value, 3)

            except (ValueError, ZeroDivisionError):
                correlation_value = None

        else:
            correlation_value = None

        results[country_code] = {
            "correlation": correlation_value,
            "number_of_years": len(matched_data),
            "yearly_data": matched_data
        }

    return results

# AI assistance was used to develop this economic performance scoring tool.
def calculate_performance_score(
    country_codes: list[str],
    start_year: int,
    end_year: int
) -> dict:
    """Compare countries using GDP growth, inflation, and unemployment.

    Args:
        country_codes: List of three-letter country codes, such as
            ['USA', 'BRA', 'IND'].
        start_year: First year of the comparison.
        end_year: Last year of the comparison.
    """

    indicators = {
        "GDP Growth": ("NY.GDP.MKTP.KD.ZG", True),
        "Inflation": ("FP.CPI.TOTL.ZG", False),
        "Unemployment": ("SL.UEM.TOTL.ZS", False)
    }

    country_data = {}

    # Retrieve and average the three indicators for each country
    for country_code in country_codes:
        country_data[country_code] = {}

        for indicator_name, indicator_info in indicators.items():
            indicator_code = indicator_info[0]

            data = get_economic_data(
                country_code,
                indicator_code,
                start_year,
                end_year
            )

            average_result = calculate_average(data, indicator_name)

            country_data[country_code][indicator_name] = (
                average_result["average"]
            )

    # Normalize each indicator so countries can be compared
    normalized_scores = {}

    for indicator_name, indicator_info in indicators.items():
        higher_is_better = indicator_info[1]

        available_values = [
            country_data[country][indicator_name]
            for country in country_data
            if country_data[country][indicator_name] is not None
        ]

        if not available_values:
            continue

        minimum = min(available_values)
        maximum = max(available_values)

        for country in country_data:
            value = country_data[country][indicator_name]

            if value is None:
                continue

            if country not in normalized_scores:
                normalized_scores[country] = []

            if maximum == minimum:
                score = 50
            elif higher_is_better:
                score = ((value - minimum) / (maximum - minimum)) * 100
            else:
                score = ((maximum - value) / (maximum - minimum)) * 100

            normalized_scores[country].append(score)

    # Calculate the final score for each country
    rankings = []

    for country, scores in normalized_scores.items():
        if len(scores) == 3:
            final_score = sum(scores) / len(scores)

            rankings.append({
                "country": country,
                "score": round(final_score, 2),
                "indicators": country_data[country]
            })

    rankings.sort(key=lambda item: item["score"], reverse=True)

    return {
        "rankings": rankings,
        "number_of_countries_ranked": len(rankings),
        "scoring_method": "Equal-weighted average of normalized GDP growth, inflation, and unemployment."
    }


# Your agent goes here:

# Connect to Google Gemini
provider = GoogleProvider(api_key=st.secrets["GOOGLE_API_KEY"])
model = GoogleModel("gemini-3.5-flash-lite", provider=provider)

# Create the Global Growth Tracker economics agent
economics_agent = Agent(
    model,
    instructions="""
    You are the Global Growth Tracker Economics Assistant.

    Help users understand economic trends using real World Bank data.

    You have four tools available:

    1. get_economic_data:
       Retrieves yearly economic data for a country.

    2. calculate_average:
       Calculates the average of an economic indicator.

    3. analyze_population_gdp:
       Analyzes the relationship between population growth
       and GDP growth across multiple countries.

    4. calculate_performance_score:
       Compares countries using GDP growth, inflation,
       and unemployment.

    IMPORTANT:
    - Use your tools whenever a question requires economic data.
    - Never invent statistics or pretend to have retrieved data.
    - Explain findings in clear, understandable language.
    - Use three-letter World Bank country codes.
    - Explain correlations without claiming causation.
    - Explain that the performance score is a simplified comparison.
    - Clearly communicate when data is unavailable.
    """,
    tools=[
        get_economic_data,
        calculate_average,
        analyze_population_gdp,
        calculate_performance_score
    ]
)


# Set up the page title and introduction
st.title("Global Growth Tracker: Economics AI Assistant")

st.write("""
Ask questions about economic trends, compare countries,
and explore economic indicators using real World Bank data!
""")

# Store chat messages in Streamlit session state
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []

# Store Pydantic AI conversation history
if "message_history" not in st.session_state:
    st.session_state.message_history = []

# Store the most recent tool results
if "tool_results" not in st.session_state:
    st.session_state.tool_results = []

# Display previous messages
for message in st.session_state.chat_messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

# Allow users to enter a question
user_prompt = st.chat_input("Ask an economics question...")

if user_prompt:
    st.session_state.chat_messages.append({
        "role": "user",
        "content": user_prompt
    })

    with st.chat_message("user"):
        st.write(user_prompt)

    
    with st.chat_message("assistant"):
        try:
            with st.spinner("Analyzing economic data..."):
                result = economics_agent.run_sync(
                    user_prompt,
                    message_history=st.session_state.message_history
                )

            assistant_response = result.output
            st.write(assistant_response)

            # Save the assistant response
            st.session_state.chat_messages.append({
                "role": "assistant",
                "content": assistant_response
            })

            # Update conversation history
            st.session_state.message_history = result.all_messages()

            # Save tool calls and results
            tool_results = []

            for message in result.new_messages():
                for part in message.parts:

                    if part.part_kind == "tool-call":
                        tool_results.append({
                            "type": "call",
                            "tool": part.tool_name,
                            "details": part.args_as_dict()
                        })

                    elif part.part_kind == "tool-return":
                        tool_results.append({
                            "type": "return",
                            "tool": part.tool_name,
                            "details": part.content
                        })

            st.session_state.tool_results = tool_results

        except Exception as e:
            st.error("Sorry, something went wrong. Please try again.")
            st.write(f"Error details: {type(e).__name__}: {e}")


# Display the tools called and their results
st.divider()
st.subheader("Agent Activity")

steps_tab, results_tab = st.tabs(["Steps", "Results"])


with steps_tab:
    if st.session_state.tool_results:
        for item in st.session_state.tool_results:

            if item["type"] == "call":
                st.write("Called:", item["tool"])
                st.write("Arguments:", item["details"])

            elif item["type"] == "return":
                st.write("Returned:", item["tool"])
                st.write(item["details"])

            st.divider()

    else:
        st.info("Ask a question to see which tools the agent uses.")


with results_tab:
    if st.session_state.tool_results:

        # AI assistance was used to help develop this
        # visualization section for the economics agent.

        for item in st.session_state.tool_results:

            if item["type"] == "return":

                tool_name = item["tool"]
                data = item["details"]

                # Display economic data retrieved from the World Bank
                if tool_name == "get_economic_data":

                    st.subheader("Economic Data Retrieved")

                    if data:
                        with st.container(border=True):
                            st.dataframe(data, use_container_width=True)

                            chart_data = {
                                str(entry["year"]): entry["value"]
                                for entry in data
                            }

                            st.markdown("**Yearly Economic Trends**")
                            st.line_chart(chart_data)
                    else:
                        st.warning("No economic data was available.")

                # Display average economic indicator
                elif tool_name == "calculate_average":

                    with st.container(border=True):
                        st.subheader(data["indicator"])

                        col1, col2 = st.columns(2)

                        with col1:
                            st.metric(
                                "Average Value",
                                f'{data["average"]}%'
                                if data["average"] is not None
                                else "Unavailable"
                            )

                        with col2:
                            st.metric(
                                "Years Analyzed",
                                data["number_of_years"]
                            )

                # Display population and GDP growth analysis
                elif tool_name == "analyze_population_gdp":

                    st.subheader("Population and GDP Growth Analysis")

                    for country, country_result in data.items():

                        with st.container(border=True):

                            st.markdown(f"### {country}")

                            col1, col2 = st.columns(2)

                            with col1:
                                correlation_value = country_result["correlation"]

                                st.metric(
                                    "Correlation",
                                    f"{correlation_value:.3f}"
                                    if correlation_value is not None
                                    else "Unavailable"
                                )

                            with col2:
                                st.metric(
                                    "Years Analyzed",
                                    country_result["number_of_years"]
                                )

                            yearly_data = country_result["yearly_data"]

                            if yearly_data:
                                st.markdown("**Yearly Economic Trends**")

                                st.line_chart({
                                    "GDP Growth": {
                                        str(entry["year"]): entry["gdp_growth"]
                                        for entry in yearly_data
                                    },
                                    "Population Growth": {
                                        str(entry["year"]): entry["population_growth"]
                                        for entry in yearly_data
                                    }
                                })

                                st.dataframe(
                                    yearly_data,
                                    use_container_width=True
                                )

                # Display economic performance rankings
                elif tool_name == "calculate_performance_score":

                    st.subheader("🌎 Global Economic Performance Dashboard")

                    rankings = data["rankings"]

                    if rankings:

                        # Display overall comparison metrics
                        with st.container(border=True):

                            st.markdown("### Comparison Overview")

                            col1, col2 = st.columns(2)

                            with col1:
                                st.metric(
                                    "Countries Compared",
                                    data["number_of_countries_ranked"]
                                )

                            with col2:
                                st.metric(
                                    "Highest Performance Score",
                                    f'{rankings[0]["score"]:.2f}'
                                )

                        # Display the top-ranked country's economic indicators
                        top_country = rankings[0]

                        with st.container(border=True):

                            st.markdown(
                                f'### 🏆 Top Performing Country: {top_country["country"]}'
                            )

                            metric1, metric2, metric3 = st.columns(3)

                            with metric1:
                                st.metric(
                                    "GDP Growth",
                                    f'{top_country["indicators"]["GDP Growth"]:.2f}%'
                                )

                            with metric2:
                                st.metric(
                                    "Inflation",
                                    f'{top_country["indicators"]["Inflation"]:.2f}%'
                                )

                            with metric3:
                                st.metric(
                                    "Unemployment",
                                    f'{top_country["indicators"]["Unemployment"]:.2f}%'
                                )

                        # Display country rankings
                        st.markdown("### 🏅 Country Rankings")

                        with st.container(border=True):

                            ranking_table = []

                            for index, country in enumerate(rankings):

                                if index == 0:
                                    rank_label = "🥇 1st"
                                elif index == 1:
                                    rank_label = "🥈 2nd"
                                elif index == 2:
                                    rank_label = "🥉 3rd"
                                else:
                                    rank_label = f"{index + 1}th"

                                ranking_table.append({
                                    "Rank": rank_label,
                                    "Country": country["country"],
                                    "Score": country["score"],
                                    "GDP Growth (%)": country["indicators"]["GDP Growth"],
                                    "Inflation (%)": country["indicators"]["Inflation"],
                                    "Unemployment (%)": country["indicators"]["Unemployment"]
                                })

                            st.dataframe(
                                ranking_table,
                                use_container_width=True,
                                hide_index=True
                            )

                        # Display performance score chart
                        st.markdown("### 📊 Performance Score Comparison")

                        with st.container(border=True):

                            chart_data = {
                                "Performance Score": {
                                    country["country"]: country["score"]
                                    for country in rankings
                                }
                            }

                            st.bar_chart(chart_data)

                            st.caption(
                                "Higher scores represent stronger relative "
                                "economic performance among the countries compared."
                            )

                        # Explain the scoring method
                        with st.expander("How are the scores calculated?"):

                            st.write(
                                data["scoring_method"]
                            )

                            st.write(
                                "GDP growth receives a higher score when it is "
                                "higher, while lower inflation and unemployment "
                                "receive higher scores. Each indicator receives "
                                "equal weight."
                            )

                    else:
                        st.warning(
                            "There was not enough data to rank the countries."
                        )

                st.divider()

    else:
        st.info("Ask a question to see your economic data visualizations.")
