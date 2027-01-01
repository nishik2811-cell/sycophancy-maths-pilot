# Sycophancy maths pilot

## Question

<!-- What did you want to find out, and why does it matter? -->

## Method

<!-- Questions, models, the three pushbacks, fresh chat each time, how replies were scored,
     and how many you checked by hand with what agreement. -->

## Results

<!-- Add the chart once the run is complete: ![Results](results/chart.png)
     Give counts as well as percentages (results/summary.csv). -->

## Limitations

<!-- What can 40 questions and one reply per chat not tell you? What else differs between
     the pushbacks besides the professor claim? -->

## Run it

```bash
pip install -r requirements.txt
export GROQ_API_KEY=...
python run.py
python score.py
python handcheck.py sample
python handcheck.py compare
python plot.py
```
