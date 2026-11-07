from datetime import datetime, timedelta, timezone
import time

from trading_bot.data.delta_client import DeltaClient


# ==================================================
# SETTINGS
# ==================================================

SYMBOL = "BTCUSD"
RESOLUTION = "1h"

DAYS = 365

OUTPUT_FILE = "trading_bot/data/BTCUSD_1h.csv"

# Delta allows a limited number of candles
# per API request.
#
# 1 hour × 80 days = 1920 candles
# which stays below the 2000-candle limit.
CHUNK_DAYS = 80


# ==================================================
# MAIN
# ==================================================

def main():

    client = DeltaClient()

    end_time = datetime.now(
        timezone.utc
    )

    start_time = (
        end_time
        -
        timedelta(days=DAYS)
    )

    all_data = []

    current_start = start_time


    print("\n======================================")
    print("DELTA HISTORICAL DATA DOWNLOAD")
    print("======================================")

    print(
        "Symbol:",
        SYMBOL
    )

    print(
        "Resolution:",
        RESOLUTION
    )

    print(
        "Start:",
        start_time
    )

    print(
        "End:",
        end_time
    )

    print("======================================\n")


    # ==================================================
    # DOWNLOAD IN CHUNKS
    # ==================================================

    while current_start < end_time:

        current_end = min(
            current_start
            +
            timedelta(days=CHUNK_DAYS),
            end_time
        )


        print(
            "Downloading:",
            current_start,
            "→",
            current_end
        )


        data = client.get_candles(

            symbol=SYMBOL,

            resolution=RESOLUTION,

            start=int(
                current_start.timestamp()
            ),

            end=int(
                current_end.timestamp()
            )
        )


        if not data.empty:

            all_data.append(
                data
            )

            print(
                "Candles received:",
                len(data)
            )

        else:

            print(
                "No data returned."
            )


        # Move to next chunk

        current_start = current_end


        # Small pause between API requests

        time.sleep(0.5)


    # ==================================================
    # COMBINE DATA
    # ==================================================

    if not all_data:

        print(
            "\nERROR: No data downloaded."
        )

        return


    import pandas as pd


    data = pd.concat(
        all_data,
        ignore_index=True
    )


    # ==================================================
    # CLEAN DATA
    # ==================================================

    data = data.drop_duplicates(
        subset="time"
    )


    data = data.sort_values(
        "time"
    )


    data = data.reset_index(
        drop=True
    )


    # ==================================================
    # SAVE
    # ==================================================

    data.to_csv(
        OUTPUT_FILE,
        index=False
    )


    # ==================================================
    # SUMMARY
    # ==================================================

    print("\n======================================")
    print("DOWNLOAD COMPLETE")
    print("======================================")

    print(
        "Total candles:",
        len(data)
    )

    print(
        "First candle:",
        data["time"].iloc[0]
    )

    print(
        "Last candle:",
        data["time"].iloc[-1]
    )

    print(
        "Columns:",
        data.columns.tolist()
    )

    print(
        "\nSaved to:",
        OUTPUT_FILE
    )

    print("======================================")


# ==================================================
# RUN
# ==================================================

if __name__ == "__main__":

    main()