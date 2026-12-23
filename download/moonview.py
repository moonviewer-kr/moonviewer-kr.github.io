# -*- coding: utf-8 -*-
"""MoonView — 내 PC 여러 대를 한 화면에 (상황판 + Moonlight 로 조작)

    python moonview.py hub      중계 — 늘 켜두는 PC 한 대
    python moonview.py agent    보여줄 PC (22대) — 중계로 먼저 접속해 간다
    python moonview.py view     보는 쪽 (집·회사) — 중계로 접속해 바둑판을 본다
    python moonview.py login    계정 로그인 창 (보는 PC 설치 때) — 이 PC 를 계정 망에 붙이고 조종받는 PC 설치 파일을 만든다

모든 PC 가 Tailscale 로 묶여 있으면 공유기 포트를 열 필요가 없다 — hub 에 중계 PC 의
Tailscale 주소(100.x.x.x)를 적는다. 바둑판 칸을 두 번 누르면 큰 창이 바로 뜨고 거기서 바로 조작한다.
고화질(Moonlight) 미리 연결은 기본으로 꺼둠 — moonview.json 에 "warm": true 로 켤 수 있다.

설정은 같은 폴더의 moonview.json. 암호(token)는 중계가 처음 켜질 때 만들어지고,
수신·보는 쪽은 그 값을 그대로 복사해 넣어야 붙는다.
"""
import sys, os, io, json, socket, struct, threading, time, hmac, secrets, base64

HERE = os.path.dirname(os.path.abspath(__file__))
CFG_PATH = os.path.join(HERE, "moonview.json")
# 프로그램 마크 (12-10 사용자 선택 D안: 파란 모니터 + 흰 초승달, 옆 아이콘과 높이 맞게 칸 꽉 채움 — 그림·.ico 는 Desktop\MoonView\아이콘)
ICON_PNG = [
    "iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAGqUlEQVR42oWWX6hdRxXGf2tm9vmXc3Nv06a5Gu1tG1sjlRprKRLwQUF9qCCCefBJDLUtgm2wQqEiJwf0oX0xjVo12FqsD2LxQZQqRRBMfYgWI60a1LQYKaVpc2+S+++cs/fMLB9m73P3OffcdsMws2fPrO9b3/r27C2oCiL6gav6oBjuZ8ABk+PEIxJAPEgA47fGE3Nh+/zM5x41EW+UVyTnh789Jo+jKoKq3HKJU9kC9+hlkOHsgFUwE8AGwIP6tydhtsDHcxbIHPir/Ph3j3Cv3HJRv2oXOBnfxEuBNRGZFcyWwMNRam2FrkAoakA7Eaj3BWoiod3BFRs8IAde01eNZYlNkICZlZEL4AsYjOD9bfjk9bDUhu++DKsDcHF7pjuWLYBRYuZACi44zVmKASM1WSnHlFlvjGBB4JGD8Ln90LJw3x/h4irMCWgxuafqp2MRAAUBwwgElpwWmPpGrW0wAdZHcFMTTt0BN3cB4MRL8Nyr8O4G+DytmwafiFXFAwSQRAIDxmk+g3Up16iAPQI/uRPe2wGvsJbDs/+CaySB4yH6GomdkilBJ5rCNgLjYAEGAzhRgo8CNC28eBHeuAILFmKRiE6DTcfaCVwAp8X2jRJgbQh3LcDd+yEoWEnyn18GPwLNytrPqvc4joLKTOCqJQWm6xdhNITP7k+gWi6G9CZoDqqzCGh5r6mpYNASuE5EagpMlUA8+ACdCHfsSaCmJAFwXaskgJL2alkCTSYpCRjA1ICEGoExGamVoMokpMOlK3B9O4EKWxIc2gfNGIgj0EK3E6jcrgJV9giClmTKcblmWwk0pMBiwEglPBhJsn9wET60V/nrfyO7nRJLFaLXKcPNynhSfkEwmidAzRXNI5oHpIisbwauDnXsAYCoichDnzCEoSeOAuIDmgcoIoSIxIhERWLExIgELefK+ek1mqcAmge0CMQ8YH1gdS1w7s2YzFYysCaROHzA8M3PZFxa8eSDgIsRoxGrCdRqxBHBR7QCDLEGvnVvtNgCT30kluPf/NNTq8K4FCHClz+ecfKLLTomsrzi2dwIFKNIkUeGm4HLlwNGlbZNRKqME3BNlb2nNjV9gBTxWn5EUh8L5ff37+LgPkOISQGmynHxcuSXp3PO/KPgrZUIERY6hjsPOg7eYHn8mQEEcCJYTZ9ji+AAqyB7v7eudfCqd1FZX48cXnL86itzSAlaJzFNapgr3kO3k2R76LE1zpwtmO8YJG6BW8BpGht8TKATLRJzZT4T/nQu54Fn1kESmA8QY/KFKT3hA4QAzUzodgQFjn9/gxf+UjDfEajAtdbK88WZWtap1/JnQgke9rSEn58esrwc+NYXuhxYtBOeEAFTm7rweuA7P93kzNmC63YLxC25x9JXSijIvkevXjZqd0vuRYJKBS41X2QKq6uRa1qGzx9ucvddTW59j2X3rqT/2obyymueP/w55/kXcjbWlYXOdnALFQF1ODUxrMq7vr36pG3MHY2rK4WJJpsGr8ZZhBhgc6B0nLC4YLh2l8ECa+vKlSuRUAjzbaFpeRtwQWIsus2FzOfrT8lS7+Kil/Zpl829L15diRJVK9D0S5XKUwVoGDFGRWL1xwQ0rdCyggMlajTMlt2pYBSZa8+bYrRx3sDHBGDxGytLDWn9SIrwKUtLJgiEFKgKIsUGNnqcmLKWYFUwqjhxNLO5MbirZ16ajzBQK/Z5ZOO+J57ac0HoqaEvEeCmr49uR/2tMhy66n+QAI2xcSxW/aOZbd4gfqRORCyCjaqZa4qE4n/OyMM22LHLK5INIDOZN0b+/YMnmy8B9Hpq0gvb6xmOH1dElHe4Pvql5bOZax+i2IxOjEmZaWxmXaN+8LdfP73wYd7xUun1jku/34/Jxv1+RETpqeEXaj9y74vZTlstoqmukydbebjsmECvp+7IEbW9nhoQ7ff7sfaVn2QHorfds/zphmkfwg9w2C0PaDjWMI1F8blaEUl1Vs2kIYTijaaxJwzgMJgYaboWEvOXn3i6+1wVe+Icqd8cOaL22Wcl3Hb00oON1rUnbAylkbacTL6GiZ6xCmydbJk4Wo1u7ahNzxoG8s2Nh0/+rPtYhTGTQHXdfvSt8851bjT5wFuwlZFKQGupMp981QyqViW4ydLEpmtb9aPX52/u3tjvS6wrYSYLpYb0vv6naTvWijonUjbjLOJ2Ak8EjTjE2XK9E3EWbNtm1iHn+3208sD48z7LA5lpfE2Lzb9n0hCLqq0ZbhrcTp3tdVMaVc0kk+iLc5nosVmC/x9hJjtRaQq8IgAAAABJRU5ErkJggg==",
    "iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAYAAABXAvmHAAALNUlEQVR42q2YbYwlVZnHf885p+7tl+npnpmehmEEZlhkV0GEGI0v+L5gNJEskR4/6GZFTcxmWZL9sFHU2E7iWzRRomhUxBf8tNMkYoSgDioqRhPXyBroGBRFRlYQeqanp7vvS9U5jx9O1a2q23W7e4iVnNx7z6166v//Py/nOUcAULWI+Iv/X/e3p7lRM66TPs8lY0w8SADxQCi/S/4dX59j6P+m59jGRm0ujq6B34nyLT3Frd/9gDw9f0zt4hHxMq9qF0X8xc/o1ckYXzKOw7oBdHODfw8ATeTPxm4AK2ANhD5/9F3e8/33yfH5Y2oF4JJT+jqT8H08Vs/gJWBEkZ0aH77H5PP6bLwzym6G4gkuwUrAa8Y1994sP5R/Oq37sh7/ZxMO6hqZKG6nClXvMQFsDjrL4hgjzrMT7+xQHAlkicOp54mW8EKXdrnJTnDQn8QbcJobLB7Q/HthtPp/MWcVeil0+tBS2N+Cg1Pw6AqE3COa3z/SbvX//PvwPQQQxWU9/Ng4B32Xm5ymHAnrKAHREcapAK8atwEyD6s9ODwO15wHV83C86fh80vw8FPQljKUhsWhAnwU6Box4mVAtI8SOOI04yLtI3hklHHCEAAPTiPwvQ5uugSOnA+7k/iCWx6C25dgNsmfGaH8JrtbCCgaCeTDhABGucjhaekW4dHkeqdwsgsv3wMfvwwOTUbgCnzvBHzuNxF8yMo41rMQZ5TywiYiLafpaLc2KeQCLHfh2nPhlisgMZAqOGDDw6cfhHEgpCOU3UL5TSE1pHz1klwxhx8Rew0vdwqnu/DaWfjslbE2BwUDiMA9j8HvlmG2BT7bgbKjvD6kfJP6xZzTbLRCVWImQCeFAy349BUV8AKq0eA9f4geqqp/VhWnWrrroVKSGCIzINBUcaoARGGjB++/HGbb4DWSUI3qL3fgt0/H2u+zEsx2lWwr5YcBD4eQAI6szr5JNauw1oMXz8CbD0blrZSJK8CJM7CyEQnoTirOCG9sB7hQvricZqOVL5JKAnT78NYLo9o+j/uCAMBKB9IejLu4eI0sCpuU1/ydCip11ZEaYGnwittJne57mHXwmnMHC8mmS4gCqMCwV0vltUJM83t0EDaC5gYKm1oSqaqFDIXQFuXMKHR6cOleOG8i2jAyVM6AvWOQaEzgQtmShOZx3zAXFKkprwPly0sHJKLyOnhzGUKj6jTQ75eLVTX+qwQumIa9ibKyDgmatw+a29VayAwrP8gkHSJRy4ehufy30QyKUXhj8NvHOZ/G2h73PkOhk5fT6TF4wZzS6QbEBzTLhw+Qafk7C5CFnIAigxGisqp5qIXyP9X8v5D/Vz5jKAj4ZhJxTrEoo66C1HWXgu9HAlQAF6C1QoyQd486RGJLwIponajTyq6rrNMV12sksNaVQfIMX9ZEe1f/o+HK8zIeOhGYcrEXqiZrc2OmtUZBtDlUqJTWaogZzZRisMn1gZAFTAicWAmDkBnlhcTCh97k0Czg0zCwV/UGIapOrrKE+qBQvsEzxTNU5swm19Zcr4Qs0FLlkb8GOmneOjQQMAZ8gBcfMnz42oTl0x58fInmMb8J0ABUGORA9R4qoSJDOVEQNZppHXSedAWxkAbaBP607HnwLyHaC81esDmJd7wy4SPXt1k94+mse6wqRsvYjkDrgJwQhfRVz4RNgIc9ZmqVoSnxspiUvW7gzt+kI0NomMS7X9/iG/85wQWzwvKKp9PxEAKWWBCcxGFQfKqcOu1JjDLZVkI2gmiohFdBcu62jhaLilSWdsmTTvKk1gwS4P7/mOD8GbNpQRu+fIhkNnrK4k963P3zPr//s2djI9o3CFZgzAnnzBiuuiLh5Zc7PvXVDt2Okti4mBnAAkYFk3cBccTfsv+L6ypeK7v+ctUsTwYUB6ysBa6/POG2t02SeXB2a2+EEHOjuP74F8+jT3ieXglkGcxMCs+Zsxw+zzIzJXz0y+t854d99k4J6kuQxbDFby3nXKwMEWTZQpQk4pySeZhpwZ2/7PHqf3C8/aVtUh8rz6jLmHJdsgYOH7AcPtD8wF0/6HHXfT32TQk+06jutu20YOLpm5bnMYXyvuwSi7OZkCm7W8J7/2ed4w+lJDaeSujoNQ7JT9SKNsTH6krmoZ/G+Qd+nfKZb2wwMyl5eFXUHiguFU9UQqkMmTJ8BiFVO1jSfG+gWIV3fWmVO3/Rw9m8xd6GCHnOGMn3shZaCXz3gT4fvGUNJ+AkKjsKvK2BF4wST+GawWvltEzLRszHZA4KN952hl8+kvLf/zLB7G4zWNCCjiYgAtbCydXAV+7s8K3jPXa1BWcisa2UN0PgDSDnfHJ1WTB7Jc1UQjwbGgVeKr28CWBUWVlVDu0zvP2141z7sjaHztk6s0886Tn+8z7f/lGPJ58KzEzKIMZ3FjaCUVUrTkTDSTnnE6v3WDfxRu2cCRLEVsGX8V8HX51zebvd7Sqzu4XLDyW88CLHoXMte6cMAqysKiee8iw9mvHIYxmnV5WptmEsiUXDbBM2m5VX33a7jM8698qBj61dY2zyPe12MgnqtlO+XmrzUibgTGzeev34aYBE4kuLxGw7mGgJLSuDpm7nCSuV8ilZy407zbI3CMCBD5/8WjK55x1+5VTfBBJRZDvw4ouEq9dpa6JXjOZlrrhHiDuvCvCzBq+qRkinxqdbnY3TX//iN2dusMwfs/v2v+jekK5d4camn0c/FXzw4jUQCBII4jVIIBA0iI9zRgmGclgRMYhIiMkomm/IqyNIDkrVKN4g8dnCjkrNppF8TglWUGcSMzk2Zfv9zt1zsuvf5i65VCXuokVZUHN+un6zqLnRkpwragdVqVad/OZabBE0PYP4NLYITZVDI3hBcSahlUyVNrShvg9aiLzaBNDQf9Lgb529YPzjR49KAC1as5wE8Jz/WtnrWmOvlH72fPXppPXo4DAqP6GrARPEKOpC+FdrkgvxPbViZBh8/FR1ti0Ssj8ZkW8aMWIUrd7rqs/FcJPEJOsWu9S26z/9zO0zJ6uY6+3YMbUcEc+zuF7yzpXjzo3/s6ZnvEXsJvBRfT+WTNuQbtz3na/vvvrZvGd+Xu3iYolRGrZWwiLm1Q8jOzH4NJj9EHqPr/zAJROvqhHY1EHi28mUDenGT1Yu3P36OTB/jQ1L7XpNw3uWltDFxaJ2VU7mGpoXBfyPh1jHb4vAfO32tT3o3Cn0iV0xZkOD8kWeCLFJQ2FuCd2zB+XU5g3eUv5ZVXrU5baVWFUWZUtD/lfAVe88mZm8R2wCX3SXJkZtloPbBmCZmyObxS2fX1DDUQmX3fDMdSYZe4v4dMoCEoLEimKwAjERwyuscfvEZ2oQaa7zqlYSEfXLTszPjCIFMatgRNSg4mRsTUJ21xfumDi2sLBgjh49Gs6awPz8Mbu4eMRf+q5nPpC0933EhBSDDsphdVdkANINJGRDC1HTIqU4cbSSyVqoWa1VNloGOt3VT3z+jumbFxbUxLK5UwK58i+4YeUijP+9UVFR722+wWrqEK2KsYgI2/c2gmpcvKS2uzLljkutGElMy4bQv+yWO6YeHkXCNKq/FImJZFc6N4mQqUUSg1iLsRapDzXW7AB8xTNiMNaoWEMxjDWFPREnGrRlWsFhXwTA/c1YG5N4kcXIzrrHLSoa3ay2Ettmi2pzdo1ZvsGv2YxLlBGMFf84wNJc89lmIysWj/iFBTUPfnn6f+mvf7s9Pms3byqo5YM9y53UVuAN6NT4lEv768fHHtv1wMKCmlElVbYuYfCSty1PmbH2rRa5TkJ/wqDm76l87f/4nDqTdCx6d9v1/v3o7TMnVVVEmsvp3wB4vKz46BkHQgAAAABJRU5ErkJggg==",
    "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAPMElEQVR42s2be4wk1XXGf+dW9WMeOzvLwobFgGADNmDADnEsSKzsOIogliVDHoOUWBaCIAhxYiRHji2wPVmbkBDysBxC4mBbsEiJw1jRykokEzlmx0qUFZGVxSZgRBTAODzW+5hHz0w/6t6TP25VdVV1VU/37EZxSaWqrr597/3O/c7jnlMtJIeqIKIAl7f1UrHcQsQN0uNtROwQBzgQja/xicbXIc+Sz2V9pL8rPqvoY+RxFERZM8oLIjxplMf+8S55sYhVsg/2q4ZvtlgQ4bdMwCwd0A5IVAF+OxMfEfxQoEPGyfULGAFjQHssY3lo4xQHlg5IlGCW5GbfSd1ZDzgUzDBnjwM9rCgiiuEMrfa4YM6Q0BwWNULQmIBei8M9x03f+ISsoCqCanAFBNEy/xTsYL89Rk8gFEW2u9pj0b9i4sMEMrZKKYhFsUSNKWrRJkvTba7nOaxBxPZO8kkzy/7oGF2UGhZRC8SnWt+ZFj6n95lr7lmmjVo/GeMgcIO/L/ZV1kdZn6VzcCXfOQSl1m3RbUywf73OJxcXxcqly7pPu3xXlCY9RHzDM0ZBcRCon3g38mcUwbSBulT3sV37MLQ9YBQ1ASqONiFXhbbN7cEEk7qCFcVo/CONf6SZQdJnmU5L28fPjEIvgtUe1IG3NOGSXXD1LDx7Av7lDWhKnx06xjhUjV3Shzjv6MSfohGu3mDS9bg9xPI+baPqYp0vDIJmBisMiiufuAFsBCtdOK8Bv3QB/MJeuHwGZmrwrTfg8e9BqDGVh0y8ahxKwA/MK2FA4u7696IRqo73ycWvaMvAFNH4FCwzhCGw2oGdAXzoQvi1C2FPM402+Mb/wG/+K0wazwq11e51LENYYRxj2vtrfCbuUZT1EMtUGZVGoXoyaLryCic6sH83fPoKuGTag+45P+D3W3DP0zApUFdwBeozIsOGtcn2gSaBTv+aZYPAVMg2KZgFb+IBlztw1z74+GV+EKseeCAgAvd9G5Y3YTYEWwV+DKqnvytpXwZeCvcohAkFy3RnVENIDP7ey+DOH49Nh3rgNr4++Soc/gGcVfNeYFR7MsDCIYxJ5lIFPmVAxi54Bmwl8QLVs4MGCqfa8LG3efCR9lecWOcUePR5b/Rcxp9vKeQtBFQ6V6rBS4lgwpzFL6HUMPChwqkOfGAv3P3W/monnbtYBb57Ao6+6XXfRdVC3tLtFedVeGaqwGu1YPo2YEwKGgdtC+c34L6r/CpLgWox03jqVdjswGRjUPdHovUIamkYPHIusIIVYRqEjElBUdjowMeugrMa/dWnZLCjb3pVcVFM/4pxtmMIyYCXAvBKG5BhRcqAkSK8DPj1LvzELNx0gad6EbzGvrZr4QcrUNNM/F4xzjC3NyzCK4IqtfjJM61iwBhuTxTaPfjgRX1LX3WsdmFl08cI6SZqGK1HifBUc+Gtl7hUr3YF+DwDtjI4me87FvbW4YbzYksvJchjo9CNoNvb2qVVs1Az89LS8LZyteNPw1QiFwdUgc9S0Ci0ujD3Ftjd7Fv6qqMWeG/RiWK5bGFwxWnGFmjGOOpoEV6OFdoXQq6dZBjgxqMgQK8HP7U7dnWUW+BkxJkG7AhhJYJQ+tSnsLrqNGMItSAg3SLCE7+Hz7EiganldkFLvMCovrimcPns4AoU8SvQCGDvFLx0DJo1zWx9NTOOZoSs5fQfJbzN6bhm1rpoK/rCMlRkVqqeWev38OdODhcAgIsZc/Uepdtznt7Woc55y2kdav29xp/Te+fiZ+r1zCmi6mmduyZCyz8TJd8uFmyxD6MVaa+ydBTO7/MbwHRtawEkX753H9RRXJQBZfv3XiD+s1qXA598LgUfAx/8LqZqtp3GFCv0Ue0FKmwBFsQowXDogHeRClxzvnDFOcr3XlcmQ3BWB1xaavRSg6vVEV5Gz8nqfnr1NM+rhMTqkm9vKumfSyx6KSbU7EVK1+XD3WFqEBr40LuEzbZDXJ/mRfon4yT3WTonKyapOmSeFRkQt9mSFU5jG5CjegZsTkf9vXHKZsdxclMZ5TDGz+WX3xnwrgtgdd1hNNZ3Nwhec+D7Ex8E1VeLop4PCiapFGUF6IVr+rqmGT0s01H/XJyj3VFeXdHE1TKCGaAWwGc/UCNEsbFB9MIt6LstgiJn4IazIr/qOWFVsMJQnIhz6SpQQlOsYiPH0dfdSCqQRIrWwTsuMHz2F+ucWosNW5YBrg8+Wc1qUFWsyFv54azQJCPk8kaoJPjQjG92QAPlyCsWJSQwI2kCgfFC+NVrQ1ZbdQ480WZnU6gZsFYrwlspCWSS8FYRycb4MmDghkeMvr3J0d8VqOgGGeAix4RRvvOa5fljLk18jCOEO3++zuduaaLWsbJmCVAMeZdV5vb89173A6M4q7go+c5VuMcSVqQht2Iq9bDMSseUNaqsbTr+7mjk12hEAWSFcPPP1Pnq705z7aUBp9Ys6xseWGi8+/QpbI1XyZ+B+N+7SDm17GjWYNc02EjjNHpebSgRpBeOS4Uhe764qUlcns/3aybnrpm8vGLUB0TTNVj68BR7piXd/496WEeqPl870uUrT3V45r8iNttKKFALvHoYkTQusdbHH+fMCnPX1Ln+uhr3P7LBqRWlEQcdad4fMLHCmFhN+nUBSdvJOV/Y0Dx4LRQqMhsR1xdKTZQTa8pv/HSdB26cIIr9/ThHcSf5/CuWI8/1+M+XIl477lhrKc7BRF3YvUO4eG/AO98acs1lIXvOMjz0t5s8dqjN2TsNzo4HPhXA2Q+3VDKrK5lILCeEXGVG09rfRlv5+zumec8lYW5Vxzms8/FCkUDdHlin1Gsy0O+/P9vj7j9oMd0cXPmkGpQTQqVgXCYOSNxKYROiuWeZAMYpgSq//Tctjq25VL/HPYIYvEvio7iPeg0mGh68xoVWVTi+7Lj/r9epmXLX1k9/FzdHeXfoS2RVOu/yrEh9aSah4SJlIoRXjztufWSNVlu3LYQkXgiMZ0MSYyQG1inUQthsK/d8rsWbP3RM1CV1dcnqmgILBmqCA6pQZfB0OPgkxLQRzDbhyIsRH/yLNU61PBMiO1qQtGUUKX4LHhhYaSm/82CL7zwfsXNK0kLIALVTFegLpQy8KJjtrHzyObEPtge7J4R/e6HLjQ+ucPSliDCI64NuPDeZyWZhY4BBAM/9d8Rdn1nl6HM9du0QX1gdAl4K1t5kkicmIyD5sT9ZcTiRMmu/Ffi8x1BCYH1TaQbwkfdPcscNE56m9NUijd5kEHA2qEqMXrujfOXrbR471CbqKtMTo4E3JeDT9qnRVJU9D6790CBnE0UqKrJd8Em7AMVZWF1Trrow5LbrJ3j/uxvMTkupG6zKKq+0lG8+3WHxyQ4vvmyZmfRxwVa0Hw28aiChoPa4nPvAyj9LOPle2uuKeqM4Lvj+yxT+3igEeIPV7cHFewLmrq7xnivrXHFRyLlnGRq1POpOTzl20vHCy5ann+1x5Jkurx1zNGvCVF1yhc/TXnlVV69NiYs2npK9D6zfIWHzC7qx4kSNOV3wkilXBfG7Ad2ep3IoMDtl2DNr2D1t2DHhQaxvKitrysllR2vdG+GphtCsSfqajjlD4I3Pzbtmfadx0eadsvsB3VHvrT5jgsZF2tlUUTE5Y7hN8LkJCITiJ+2sj901rhEahFAgDIR64PMGBsBJ/xWXMwpeXT2cEGc7L/fCzjvMiY/LGi78qAkaImqsWKdnErzfrnoKq/OMmKgJ0xPCzknDzKS/n6jF9UUH+n8FHtVQAlsP62Ik+OiXv3zOmuEJDV7/9NQh11q+L2jO1HCi4pzNGcPTAG/SZGQ8YU3KbJIWSNJEaOK6zjD4OBlqDUYnm9O1brt1318+NnVofl7jmu68BiyKveBTq/eI1H9f1KDtNcVhY5AyCFgHX0KkLPISYxDJg5JKYeXbqYpXhn57zbcPSsBnhKjxNWjWZ0Q0wrnuvQ8/On3//LwGi4ti+6Y4FsL5967+bKDhAtb+XBBMpQG6VG6UqsLNOHcTbSC2lwlKRgZPaOqE4WRpdFc5Zobyif2xvTaBCb6pUXTg4YOT30rAD9Y1YiEAXPiJ9Z8MIrdfI71SNJrF+rdC0hKV7dM+CySzImIUJ8q1xpjzxPVUMDLqygemLjj7mhE5YsAYRfvtTc4lJuMOMoTlMKg9WzNm6fNfrH8bIAu+vLCzoIbfQ5M/FJzu8e5bTz4R1HfMu+6yNZhga/BeXxv1XYHtri3+w6M7b+aMHCoLC8iBA+LKstaUCWI/mCUOw3NzYwljPo5mAfv96VNfDes7bnLdFWuQYCvw8dU26jsD220daqzP/ErS17iQjx07LHNzcwCuCDw5wspfHxC3lBbExzsWPdVYXBR73W3LKoWNyDDwJpMJNqCLi2KTvrYzl6Wl4d+Hp0Op4dJHQEVYSet7o4DPusxknKSvLTbP21LZsRNY8/MasKCmn2MpP5eWxIKooW+8RgGfy+H5fy6kfQ07VVXm5zUYF894DFhQs3jAU3H/gjY7q9U2pNEhYJ3I6UroU9sjgs+easJbbtHmxhTh+Y1qGzAzg4pIO65wyjhskHHAc0Dclbcv3ywS3iku2mdwQVKZCQqRn/GFGzW4s42YCV+JHT3CC8QgqpsGOS4gBtEsQ4LcXsO40ISviHVfeujg5MGFBTVVRm97AojBv/22E5+pNXd9CtvxwY3EwYkWwCcTFRAXMS74NLcnhkDCfACl5emt0NSoh4bO5trn//zxmbtHFYKMovOLi2Lf/uun5sLa1FPaXY0EFYNIkhovxv2FYMe33V5sr6KqJn7lKQ9eY/BxP6JqVNxUc0et19m48U8PTn3tiXkNbt7Ce5hRfKm3se5Wg6ioYpDAKMaAMYIREWNEjBHSUwT/bPvgERCT9A25/o2Y/JhIIKioxYHelrjj0/YCS3NzzlNFLxS1YoRtbmzOzK6utI90n2BE1Rmjej7A4uLWccyWAth/+LDxDc1rRkIniv4ogo/fFdRQjAPe8Oq7Nb4tG+zZ48NgI+bxQIzx4NT9yIFX1UBF6wHGSHAwE5KfngAWF8UuLKj5jy/Nft1unvizemNXGAR1U1ZtGQd8VdHCJIatuK0tGNgseAOEQU0mm9O19mbrkT86OPnEwoKam0cIn8eOA667fe3DIuYjYnv7RG1g4hT//9fK++Sr2NDUXwb3V3/4aPOPFRUZMTz+X0lUSj1d1dgFAAAAAElFTkSuQmCC",
]
OPENED_PATH = os.environ.get("MOONVIEW_OPENED") or os.path.join(HERE, "moonview_opened.json")   # 바둑판이 띄워둔 Moonlight 들 (다시 켜도 이어 쓰기)
DEFAULT = {
    "hub": "127.0.0.1",     # 중계 주소 (수신·보는 쪽이 접속할 곳)
    "port": 47800,
    "bind": "0.0.0.0",      # 중계가 귀 기울일 주소
    "token": "",            # 암호 — 셋이 같아야 한다
    "id": "",               # 수신 PC 고유 이름 (비우면 컴퓨터 이름)
    "name": "",             # 상황판에 보일 이름표
    "no": 0,                # 상황판 순서
    "thumb_w": 480, "thumb_q": 55, "thumb_sec": 1.5,
    "cols": 6,
    "ratio": [16, 9],       # 바둑판 칸 비율 가로:세로 — [PC 배치 설정] 에서 정한다 (리모트티처럼)
    "hotkeys": None,        # 단축키 — [환경 설정] 단축키 표에서 정한다 (None = 리모트티와 같은 기본값)
    "hotkeys_off": False,   # 단축키 사용 안 함
    "mon_ms": 500, "mon_q": 0,   # 중계만 씀: [모니터링 화면 설정] 새로고침 주기(ms)·화질(%) — 0 이면 수신 PC 기본값
    "moon_addr": "",        # 이 PC 로 Moonlight 가 붙을 주소 (비우면 Tailscale 주소를 스스로 찾음)
    "moonlight": r"C:\Program Files\Moonlight Game Streaming\Moonlight.exe",
    "moon_app": "Desktop",  # Sunshine 쪽 앱 이름
    # 창으로 열고, 원격 데스크톱처럼 마우스가 창 안팎을 자유롭게 (갇히지 않음)
    "moon_args": "--display-mode windowed --absolute-mouse",
    # 창 크기 — "auto" 면 보는 PC 화면의 80% (창이 화면보다 크면 마우스가 창 밖으로 못 나간다)
    "moon_size": "auto",
    "keys": {},             # Moonlight 단축키 대신 누를 키 — 바둑판의 [키 설정] 에서 정한다
    # 미리 연결: 바둑판을 켜면 모든 PC 에 Moonlight 를 미리 붙여 숨겨둔다 → 두 번 누르면 기다림 없이 바로
    "warm": False,          # 꺼둠 (12-10 사용자: 소리·고화질 필요 없음, 큰 창으로 바로 조작이면 됨 — 부하도 적게)
    "moon_fps": 30,         # 미리 연결해 둔 화면 초당 장수 (20대 동시라 회선·회사 PC 부담 줄이려고)
    "moon_kbps": 6000,      # 한 대당 화질(전송량) — 회사 인터넷이 버거우면 낮춘다
    # 부드럽게 (12-10 사용자 선택): 두 번 누르면 큰 창이 바로 뜨고, 뒤에서 Moonlight 가 붙으면(약 5초) 60장 화면으로 넘어간다.
    # 한 번 연 PC 는 숨겨 두었다가 다시 열 때 바로 — 부하가 쌓이지 않게 최근 smooth_keep 대만 남긴다
    "smooth": True, "smooth_fps": 60, "smooth_kbps": 8000, "smooth_w": None, "smooth_keep": 2,
    # TCP 화면 (12-12, 리모트티 방식): 게임 PC 가 화면을 그래픽카드로 동영상 압축해 TCP 로 보낸다 — 조각이 빠지지 않아 멈춤·흐림이 없다.
    # 켜져 있으면 Moonlight 대신 이걸 쓴다 (수신 PC 가 옛 버전이면 예전 방식). 화질은 [환경 설정 → PC 배치]
    "vid": True, "vid_kbps": 15000, "vid_fps": 60,
    # 사이트 자동 업데이트 (12-13 사용자: "내가 수정하면 사용자들이 전부 수정이 가능해야") — 메인 PC(중계)가 30분마다
    # 사이트의 latest.json 을 보고, 개발자 서명이 맞는 새 moonview.py 면 받아서 자기 PC 들에 나눠 준다.
    # 개발자 집 메인 PC 는 직접 배포하므로 moonview.json 에서 false.
    "site_update": True, "site_url": "",
}
T_HELLO, T_THUMB, T_LIST, T_PING = 1, 2, 3, 4
T_FOCUS, T_BIG = 5, 6       # 크게 보기: 보는 쪽 → 중계 → 수신 "이 PC 크게 보내줘" / 수신 → 중계 → 보는 쪽 큰 화면
T_INPUT = 7                 # 큰 창에서 누른 마우스·키 — 보는 쪽 → 중계 → 수신 PC 가 그대로 누른다
T_UPDATE = 8                # [모두 업데이트]: 보는 쪽 → 중계 (요청) / 중계 → 수신 (새 moonview.py) / 중계 → 보는 쪽 (결과)
T_STAT = 10                 # 수신 → 중계 → 보는 쪽: CPU·램·남은 용량·해상도·켜진 시간 ([메인 리스트])
T_MON = 11                  # 보는 쪽 → 중계 → 수신: 바둑판 새로고침 주기·화질 ([모니터링 화면 설정])
T_CUR = 12                  # 수신 → 중계 → 크게 보는 바둑판: 그 PC 의 지금 마우스 모양 (.cur 내용, 숨김이면 빈 것)
T_DIAG = 14                 # 바둑판 → 중계 기록: 고화질(Moonlight) 끊김 상태 (회사 바둑판 상태를 집에서 보려고)
T_MOONV = 15                # 바둑판 → 중계 → 수신: "이 PC 를 고화질로 보는 중" — 그동안 작은 그림 찍기를 쉰다 (온 화면 찍기가 게임 PC 화면을 잠깐 멈춰 고화질이 툭툭 끊겨서)
T_FILE = 13                 # 파일 주고받기 (⇆): 바둑판 ↔ 중계 ↔ 수신 — 머리(JSON) + 내용, 한 번에 FILE_CHUNK 씩 주고받기
FILE_CHUNK = 512 * 1024
T_VID = 16                  # TCP 화면 (리모트티 방식): 중계 → 수신 "보내기 시작"(JSON) / 수신 → 중계 → 바둑판 H.264 한 장씩
T_RENAME = 18                # 바둑판 → 중계: PC 번호·이름 바꾸기 {"set":[{id,no,name}], "reset":[id]} — 중계가 기억한다 (12-14)
T_VINFO = 17                # 수신 → 바둑판: TCP 화면 압축기 이름·크기 (JSON)
T_SPOT = 20                 # 자리 단추 15칸: 바둑판 → 중계 (바꿈) / 중계 → 모든 바둑판 — 같은 아이디(같은 중계) 바둑판끼리 함께 (12-18)
T_CLIP = 19                 # 수신 → 중계 → 그 PC 를 크게 보는 바둑판: 그 PC 에서 복사한 글 (반대로는 T_INPUT {"t":"clip"}) — PC 사이 복사·붙여넣기 (12-15)
VID_MIN = "20261210.59"     # 이 버전부터 수신 PC 가 TCP 화면을 보낼 수 있다
FILE_VER = "20261210.19"    # 이 버전부터 수신 PC 가 파일을 주고받을 수 있다
T_VUPDATE = 9               # 중계 → 누른 바둑판: 새 moonview.py (바둑판도 스스로 바꾸고 다시 켠다)
BIG_Q, BIG_SEC, BIG_MAXW = 75, 0.1, 2560    # 크게 보기 화질·간격 (큰 창이 열려 있는 동안만)
MAX_MSG = 8 * 1024 * 1024
VERSION = "20261210.234"      # 수신 PC 가 조작을 받을 수 있는 버전인지 바둑판이 알아보는 표시
AGENT_VER = "20261210.234"   # 수신(게임 PC) 쪽 코드가 마지막으로 바뀐 버전 — [메인 리스트] 에서 이보다 옛 PC 만 초록 '업데이트 필요'
UPDATE_MIN = "20261210.8"   # 이 버전부터 [모두 업데이트] 를 받을 수 있다 (그 전 버전은 bat 로 한 번 직접)
VIEW_UPDATE_MIN = "20261210.9"   # 바둑판(보는 쪽)도 [모두 업데이트] 로 같이 바뀌는 버전


def ver_tuple(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except Exception:
        return (0,)


SITE_URL = "https://moonviewer.kr/download/"
# 사이트(깃허브 페이지)는 파일을 10분까지 옛것으로 붙잡아 두고 ?t= 를 붙여도 무시한다 (12-15 실측) —
# 같은 저장소를 깃허브 API 로 먼저 받는다 (붙잡는 시간 60초). 안 되면 사이트에서. 서명을 보니 어디서 받든 안전.
SITE_API = "https://api.github.com/repos/moonviewer-kr/moonviewer-kr.github.io/contents/download/"
SIGN_N = int("ddf3d218de9c6266c8f36f941622699233918a6729cfd5ea8d7bd14ba32e2f1a6fe67919c2d34754ae2f64214a10b853b4b4cb6d9a127cb8c7339efbb62981ecf8292c811df9d7dcf533211673df1928ff65ccb277ee028d8aca2299d837bbf961be9fde133178608bf096f884622e65bf7ddec6653c722f9d8aa248f13511443058cd84745d5433ce4174fefceecdbb6bff072bd36c3259f3ce3cbf9622e2eb900751c96e7246ff5ce07b1d7dbbb2a10c8d528656e24bc2fd64b5b4931597420cbe5c4ffd522b51ed8e4fa83a9f5a7fc3d76c86cecfff1b9389f4b9a6715ff7955dcbc7cd34997a8c235c5590bf6b2bf64e3d84c7fc6fca78b90d18f52590e70731efc88b9202ccb267bb60cc3a4092528e4d8a26d72d8b711823e1604df76bbf49dca946466ebb2da7d333f5523e72c46421e5818fb900c5366aa09a19007cb60d3d2a6f72bac6f3790d3d477cb1e81a09d58a609517c93e67095d0cd0fc1a41763ec3125f34cf317c00820404e4c5d2c873fd23986febcefdad407a7af9d9", 16)   # 업데이트 서명 확인용 공개 열쇠 (서명 열쇠는 개발자 PC 에만)


def sig_ok(msg, sig_hex):
    """개발자 열쇠로 서명한 것인지 (RSA-3072 · PKCS#1 v1.5 · SHA-256). 사이트가 털려도 가짜 코드는 안 퍼진다."""
    import hashlib
    try:
        k = (SIGN_N.bit_length() + 7) // 8
        di = bytes.fromhex("3031300d060960864801650304020105000420") + hashlib.sha256(msg).digest()
        em = b"\x00\x01" + b"\xff" * (k - 3 - len(di)) + b"\x00" + di
        s = int(sig_hex, 16)
        return 0 < s < SIGN_N and pow(s, 65537, SIGN_N).to_bytes(k, "big") == em
    except Exception:
        return False


def file_version(code):
    """moonview.py 내용에서 VERSION 값을 꺼낸다 (없으면 None)."""
    import re
    m = re.search(rb'^VERSION = "([0-9.]+)"', code, re.M)
    return m.group(1).decode("ascii") if m else None
def ver_disp(v):
    """화면에 보일 버전 — 20261210.130 → 1.30 (끝 번호가 100 넘으면 1.xx, 200 넘으면 2.xx — 12-14 사용자).
    업데이트 비교는 원래 번호(ver_tuple) 그대로라 이 표시는 화면에서만."""
    try:
        n = int(str(v).rsplit(".", 1)[-1])
        return "%d.%02d" % (n // 100, n % 100)
    except Exception:
        return str(v)


ROLE = "?"


LOG_FWD = []                     # 바둑판이 자기 기록을 중계로도 보낼 때 (회사 바둑판 상태를 집에서 보려고, 12-14)


def log(*a):
    line = time.strftime("%m-%d %H:%M:%S ") + " ".join(str(x) for x in a)
    try:
        with open(os.path.join(HERE, "moonview_%s.log" % ROLE), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
    for fwd in LOG_FWD:
        try:
            fwd(line)
        except Exception:
            pass
    try:
        if sys.stdout:
            print(line, flush=True)
    except Exception:
        pass


def load_cfg(make_token=False):
    cfg = dict(DEFAULT)
    try:
        with open(CFG_PATH, encoding="utf-8") as f:
            cfg.update(json.load(f))
    except FileNotFoundError:
        pass
    if not cfg["token"] and make_token:
        cfg["token"] = secrets.token_urlsafe(24)
        with open(CFG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    return cfg


def send_msg(sock, typ, payload=b""):
    sock.sendall(struct.pack(">IB", len(payload) + 1, typ) + payload)


def recv_exact(sock, n):
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("끊김")
        buf += chunk
    return bytes(buf)


def recv_msg(sock):
    (n,) = struct.unpack(">I", recv_exact(sock, 4))
    if n < 1 or n > MAX_MSG:
        raise ConnectionError("이상한 길이 %d" % n)
    body = recv_exact(sock, n)
    return body[0], body[1:]


def tailscale_ip():
    """이 PC 의 Tailscale 주소 (100.64.0.0/10) — 없으면 빈 문자열."""
    ok = lambda ip: ip.startswith("100.") and 64 <= int(ip.split(".")[1]) <= 127
    try:
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            if ok(ip):
                return ip
    except Exception:                                      # 컴퓨터 이름이 한글이면 여기서 실패한다 (12-15 베타 '작업장1')
        pass
    try:                                                   # 이름 없이: Tailscale 주소(100.100.100.100)로 가는 길의 내 주소 (보내지는 않음)
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            u.connect(("100.100.100.100", 53))
            ip = u.getsockname()[0]
        finally:
            u.close()
        if ok(ip):
            return ip
    except Exception:
        pass
    return ""


def hello(cfg, role):
    return json.dumps({"role": role, "token": cfg["token"],
                       "id": cfg["id"] or socket.gethostname(),
                       "name": cfg["name"], "no": cfg["no"], "ver": VERSION, "sq": SUN_QUIET[0],
                       "addr": cfg["moon_addr"] or tailscale_ip()}).encode("utf-8")


# ───────────────────────── 중계 ─────────────────────────
class VConn:
    """보는 쪽 하나. 느린 회선이면 **밀린 화면은 버리고 최신만** 보낸다."""

    def __init__(self, sock):
        self.sock, self.cv, self.pending, self.dead = sock, threading.Condition(), {}, False
        self.focus, self.focus_w = None, 0                 # 지금 크게 보고 있는 PC, 원하는 폭
        self.focus_crop, self.ver = False, ""              # 클라 하나만 보기 / 바둑판 버전
        self.moonv = None                                  # 이 바둑판이 지금 고화질로 보는 PC

    def offer(self, key, typ, payload):
        with self.cv:
            self.pending[key] = (typ, payload)
            self.cv.notify()

    def pump(self):
        try:
            while not self.dead:
                with self.cv:
                    if not self.pending:
                        self.cv.wait(15)
                    if self.dead:
                        break
                    if self.pending:
                        key = next(iter(self.pending))
                        typ, payload = self.pending.pop(key)
                    else:
                        typ, payload = T_PING, b""
                send_msg(self.sock, typ, payload)
        except Exception:
            pass
        self.dead = True
        try:
            self.sock.close()
        except Exception:
            pass


def site_latest(cfg, timeout=60):
    """사이트에 이 파일보다 새 버전이 있으면 받아서 서명까지 확인 → (버전, 코드), 없거나 못 받으면 None.
    사이트(깃허브 페이지)는 10분까지 옛것을 내주고 ?t= 도 무시해서 깃허브 API 를 먼저 (12-15)."""
    import urllib.request, hashlib
    base = cfg.get("site_url") or SITE_URL

    def get(name, n):
        if not cfg.get("site_url"):                        # 시험용 주소를 쓸 땐 API 를 거치지 않는다
            try:
                return urllib.request.urlopen(urllib.request.Request(
                    SITE_API + name + "?ref=main", headers={"User-Agent": "MoonViewer/" + VERSION,
                                                            "Accept": "application/vnd.github.raw"}), timeout=timeout).read(n)
            except Exception as e:
                log("깃허브 API 로 못 받음 — 사이트에서", name, repr(e)[:80])
        return urllib.request.urlopen(urllib.request.Request(
            base + name + "?t=%d" % time.time(), headers={"User-Agent": "MoonViewer/" + VERSION}), timeout=timeout).read(n)
    meta = json.loads(get("latest.json", 4096).decode("utf-8"))
    ver, sha = str(meta.get("ver", "")), str(meta.get("sha256", ""))
    if ver_tuple(ver) <= ver_tuple(VERSION):
        return None
    if not sig_ok(("%s|%s" % (ver, sha)).encode("ascii"), str(meta.get("sig", ""))):
        log("사이트 새 버전의 서명이 안 맞음 — 받지 않음", ver)
        return None
    code = get("moonview.py", 20 << 20)
    if hashlib.sha256(code).hexdigest() != sha or file_version(code) != ver:
        log("사이트에서 받은 파일이 서명과 다름 — 쓰지 않음", ver)
        return None
    compile(code, "moonview.py", "exec")
    return ver, code


def site_write(code):
    """받은 새 코드로 이 파일을 바꾼다 (전 것은 _prev.py 로). → 이 파일 경로"""
    path = os.path.abspath(__file__)
    tmp = "%s.site%d" % (path, os.getpid())
    with open(tmp, "wb") as f:
        f.write(code)
    try:
        import shutil
        shutil.copy2(path, path[:-3] + "_prev.py")
    except Exception:
        pass
    os.replace(tmp, path)
    return path


def login_self_update():
    """로그인 창을 열기 전에 사이트 최신으로 (12-15: 로그인 전 PC 는 중계에 안 붙어 업데이트를 못 받아
    옛 Client 창(회원가입 있는 1.75)이 떴다). 새 버전이면 바꾼 파일로 다시 띄우고 끝날 때까지 기다린다
    (설치가 이 창이 닫히기를 기다리므로). → 다시 띄웠으면 True"""
    import subprocess
    try:
        got = site_latest(load_cfg(), timeout=8)
        if not got:
            return False
        path = site_write(got[1])
        log("로그인 창: 사이트 새 버전으로 바꿈", VERSION, "→", got[0])
    except Exception as e:
        log("로그인 창: 사이트 확인 못 함 — 이대로", repr(e)[:120])
        return False
    subprocess.call([sys.executable, path] + sys.argv[1:], cwd=os.path.dirname(path))
    return True


class Hub:
    def __init__(self, cfg):
        self.cfg, self.lock, self.agents, self.viewers = cfg, threading.Lock(), {}, []
        self.stats = {}                                    # 수신 PC 별 CPU·램 등 ([메인 리스트])
        self.mon = {"ms": int(cfg.get("mon_ms") or 0), "q": int(cfg.get("mon_q") or 0)}
        self.ren = {str(k): v for k, v in (cfg.get("rename") or {}).items() if isinstance(v, dict)}   # 바둑판에서 바꾼 번호·이름 (PC id → {no, name})
        self.spots = spot_norm(cfg["spots"]) if isinstance(cfg.get("spots"), list) else None   # 자리 단추 (집은 이 PC 바둑판이 쓰던 것부터)
        self.vpend, self.vids = {}, {}
        self.vaddrs = set()                                # 붙었던 바둑판 주소 (Tailscale 만료 끄기 대상)
        self.dup_ids = {str(k): [e for e in v if isinstance(e, dict)] for k, v in (cfg.get("dup_ids") or {}).items()
                        if isinstance(v, list)}            # 컴퓨터 이름이 같은 PC 들 (복사한 윈도우) → [{addr,no,name}, …] 순서가 자리 (12-18 베타 '7번 나가고 6번 나감')
        self.addr_old = {str(k): str(v) for k, v in (cfg.get("addr_old") or {}).items()}   # PC id → 망을 옮기기 전 주소 ([메인 리스트] '기존 아이피', 12-14)
        self.fflock, self.ffsem = threading.Lock(), threading.Semaphore(3)   # ffmpeg 나눠 주기 — 한 번에 3대까지                     # TCP 화면: 수신 PC 가 붙기를 기다리는 바둑판 / PC 별 보는 수

    def mon_payload(self):
        return json.dumps(self.mon).encode("utf-8")

    def stat_payload(self):
        with self.lock:
            return json.dumps(self.stats, ensure_ascii=False).encode("utf-8")

    def serve(self):
        s = socket.socket()
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((self.cfg["bind"], self.cfg["port"]))
        s.listen(64)
        log("중계 시작", self.cfg["bind"], self.cfg["port"], VERSION)
        threading.Thread(target=self.site_loop, daemon=True).start()
        threading.Thread(target=self.ts_expiry_loop, daemon=True).start()
        while True:                                        # 여기서 오류 하나로 중계가 통째로 꺼졌다 (12-16 23:10 기록 없이 꺼져 22대가 다 나감) — 기록하고 계속
            try:
                c, addr = s.accept()
            except Exception as e:
                log("연결 받기 오류 — 중계는 계속", repr(e)[:160])
                time.sleep(0.5)
                continue
            try:
                threading.Thread(target=self.handle, args=(c, addr), daemon=True).start()
            except Exception as e:
                log("연결 처리 시작 오류 — 중계는 계속", repr(e)[:160], "스레드", threading.active_count())
                c.close()
                time.sleep(0.5)

    def handle(self, c, addr):
        try:
            c.settimeout(8)
            c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)   # 마우스·키 같은 작은 신호를 모아 두지 않고 바로 (Nagle 끔 — 최대 0.2초 늦던 것)
            typ, body = recv_msg(c)
            h = json.loads(body.decode("utf-8"))
            ok = typ == T_HELLO and hmac.compare_digest(
                str(h.get("token", "")).encode("utf-8"), self.cfg["token"].encode("utf-8"))
            if not ok:
                log("거절 — 암호가 다르다", addr[0])
                return
            if h.get("role") == "agent":
                self.run_agent(c, h, addr)
            elif h.get("role") == "viewer":
                self.run_viewer(c, addr, str(h.get("ver") or "옛")[:20])
            elif h.get("role") == "vview":
                self.run_vview(c, h)
            elif h.get("role") == "vsrc":
                self.run_vsrc(c, h)
            elif h.get("role") == "ffget":
                self.run_ffget(c)
            elif h.get("role") == "check":                 # '문뷰 점검'·지킴이가 길만 확인 — 버전만 알려 주고 끝
                send_msg(c, T_HELLO, json.dumps({"ok": 1, "ver": VERSION}).encode("utf-8"))
        except Exception as e:
            log("연결 끝", addr[0], repr(e))
        finally:
            try:
                c.close()
            except Exception:
                pass

    def apply_ren(self, aid, a):
        """바둑판에서 바꾼 번호·이름을 덮어쓴다 (없으면 그 PC 가 정한 그대로). self.lock 을 잡고 부른다."""
        r = self.ren.get(aid)
        no, name = a.get("orig") or (a.get("no", 0), a.get("name", aid))
        if r:
            no = int(r.get("no", no) or 0)
            name = str(r.get("name") or name)[:80]
        a["no"], a["name"] = no, name

    def rename(self, body):
        """[번호·이름 바꾸기] — 바둑판이 보낸 것을 기억(moonview.json 'rename')하고 모든 바둑판에 새 목록."""
        f = json.loads(body.decode("utf-8"))
        with self.lock:
            for it in f.get("set") or []:
                aid = str(it.get("id") or "")
                if aid not in self.agents:
                    continue
                no = max(0, min(9999, int(it.get("no") or 0)))
                name = str(it.get("name") or "").strip()[:80]
                self.ren[aid] = {"no": no, "name": name, "base": list(self.agents[aid].get("orig") or ())}
                self.apply_ren(aid, self.agents[aid])
                log("번호·이름 바꿈", aid, no, name)
            for aid in f.get("reset") or []:
                aid = str(aid)
                if self.ren.pop(aid, None) is not None and aid in self.agents:
                    self.apply_ren(aid, self.agents[aid])
                    log("번호·이름 원래대로", aid)
            drops = []
            for aid in f.get("drop") or []:                # [바둑판에서 빼기] — 그 PC 에 '화면 보내기 끄기'를 보내고 목록에서 지운다
                aid = str(aid)
                a = self.agents.pop(aid, None)
                self.stats.pop(aid, None)
                self.ren.pop(aid, None)
                if a:
                    drops.append((aid, a.get("name"), a.get("sock"), a["wlock"]))
            ren = dict(self.ren)
        for aid, nm, sock, wl in drops:
            log("바둑판에서 뺌", aid, nm, "끄기 보냄" if sock else "끊겨 있음 — 목록에서만")
            if sock:
                try:
                    with wl:
                        send_msg(sock, T_INPUT, json.dumps({"t": "leave"}).encode("utf-8"))
                except Exception:
                    pass
        save_cfg_items({"rename": ren})
        self.push_list()

    def list_payload(self):
        with self.lock:
            lst = []
            for k, a in self.agents.items():
                d = {"id": k, "name": a["name"], "no": a["no"], "online": a["online"],
                     "addr": a["addr"], "addr_old": self.addr_old.get(k, ""), "ver": a.get("ver", "")}
                if k in self.ren and a.get("orig"):        # 바둑판에서 바꾼 PC — [원래대로] 에 보일 설치 때 번호·이름
                    d["orig_no"], d["orig_name"] = a["orig"]
                lst.append(d)
        return json.dumps(lst, ensure_ascii=False).encode("utf-8")

    def push_list(self):
        p = self.list_payload()
        with self.lock:
            vs = list(self.viewers)
        for v in vs:
            v.offer("_list", T_LIST, p)

    @staticmethod
    def thumb_payload(aid, jpg):
        b = aid.encode("utf-8")
        return struct.pack(">H", len(b)) + b + jpg

    def tell_focus(self, aid):
        """그 PC 를 크게 보는 사람이 있으면 큰 화면을 보내라고, 없으면 그만 보내라고 알린다."""
        with self.lock:
            a = self.agents.get(aid)
            if not a or not a.get("sock"):
                return
            w = max([v.focus_w for v in self.viewers if v.focus == aid] or [0])
            crop = any(v.focus_crop for v in self.viewers if v.focus == aid)
            moonv = any(v.moonv == aid for v in self.viewers) or self.vids.get(aid, 0) > 0   # TCP 화면도 — 그동안 온 화면 찍기 쉼
            sock, wl = a["sock"], a["wlock"]
        try:
            with wl:
                send_msg(sock, T_FOCUS, json.dumps({"w": w, "crop": crop, "moon": moonv}).encode("utf-8"))
        except Exception:
            pass

    def pick_aid(self, base, h, addr):
        """컴퓨터 이름(base)이 같은데 다른 PC 면 따로 자리를 준다 — 전엔 나중에 붙은 PC 가 먼저 PC 를 덮어써서
        재시작할 때마다 다른 번호가 사라졌다 (12-18 베타). 한 번 알아낸 짝은 moonview.json 'dup_ids' 에 남겨 늘 같은 자리로.
        같은 PC 가 주소만 바꿔 다시 붙는 것(망 옮김)과 헷갈리지 않게: 먼저 PC 가 15초 안에 신호를 보냈고
        주소·번호·이름까지 달라야 다른 PC 로 본다. self.lock 을 잡고 부른다."""
        me = {"addr": str(h.get("addr") or addr[0])[:64], "no": int(h.get("no") or 0), "name": str(h.get("name") or base)[:80]}
        fam = self.dup_ids.get(base)
        if fam:
            i = next((i for i, e in enumerate(fam) if e.get("no") == me["no"] and e.get("name") == me["name"]), None)
            if i is None:
                i = next((i for i, e in enumerate(fam) if e.get("addr") == me["addr"]), None)
            if i is None:
                fam.append(me)
                i = len(fam) - 1
                save_cfg_items({"dup_ids": self.dup_ids})
                log("같은 컴퓨터 이름 PC 하나 더 — 따로 자리", base, "#%d" % (i + 1), me)
            elif fam[i] != me:                             # 주소·번호·이름이 바뀌었으면 새로 기억
                fam[i] = me
                save_cfg_items({"dup_ids": self.dup_ids})
            return base if i == 0 else "%s#%d" % (base, i + 1)
        a = self.agents.get(base)
        if (a and a.get("online") and a.get("sock") is not None and time.time() - a.get("rx", 0) < 15
                and (a.get("addr") or a.get("peer")) and me["addr"] != (a.get("addr") or a.get("peer"))
                and tuple(a.get("orig") or ()) != (me["no"], me["name"])):
            old = {"addr": a.get("addr") or a.get("peer"), "no": (a.get("orig") or (0, ""))[0], "name": (a.get("orig") or (0, ""))[1]}
            self.dup_ids[base] = [old, me]
            save_cfg_items({"dup_ids": self.dup_ids})
            log("같은 컴퓨터 이름 PC 2대 — 서로 밀어내지 않게 따로 자리", base, old, me)
            return base + "#2"
        return base

    def run_agent(self, c, h, addr):
        with self.lock:
            aid = self.pick_aid(str(h.get("id") or addr[0])[:64], h, addr)
            a = self.agents.setdefault(aid, {"thumb": None, "wlock": threading.Lock()})
            prev, new_addr = a.get("addr") or "", str(h.get("addr") or "")[:64]
            if prev and new_addr and prev != new_addr and aid not in self.addr_old:   # 주소가 바뀐 PC — 처음 주소를 '기존' 으로 남긴다
                self.addr_old[aid] = prev
                save_cfg_items({"addr_old": dict(self.addr_old)})
            a.update(name=str(h.get("name") or aid)[:80], no=int(h.get("no") or 0),
                     online=True, sock=c, addr=str(h.get("addr") or "")[:64], ver=str(h.get("ver") or "")[:20], rx=time.time(), peer=addr[0])
            a["orig"] = (a["no"], a["name"])               # 그 PC 가 설치 때 정한 번호·이름
            r_ = self.ren.get(aid)
            if r_ and r_.get("base") and tuple(r_["base"]) != a["orig"]:   # 그 PC 에서 번호·이름을 새로 정함 (12-15 베타: 바꿔도 바둑판엔 옛 번호)
                self.ren.pop(aid, None)
                save_cfg_items({"rename": dict(self.ren)})
                log("번호·이름: 그 PC 가 새로 정해서 바둑판에서 바꾼 것을 지움", aid, a["orig"])
            self.apply_ren(aid, a)
        log("수신 붙음", aid, a["name"], addr[0], *(["알림: " + str(h["sq"])[:90]] if h.get("sq") else []))
        self.push_list()
        self.tell_focus(aid)                               # 다시 붙었는데 누가 크게 보고 있었으면 이어서
        if self.mon["ms"] or self.mon["q"]:                # 바둑판에서 정한 새로고침 주기·화질
            try:
                with a["wlock"]:
                    send_msg(c, T_MON, self.mon_payload())
            except Exception:
                pass
        c.settimeout(60)
        try:
            while True:
                typ, body = recv_msg(c)
                if a.get("sock") is c:
                    a["rx"] = time.time()                  # 살아 있는 표시 (같은 이름 다른 PC 가려낼 때)
                if typ == T_STAT:                          # CPU·램 등 → 보는 쪽들의 [메인 리스트]
                    try:
                        d = json.loads(body.decode("utf-8"))
                    except Exception:
                        continue
                    if isinstance(d, dict):
                        with self.lock:
                            self.stats[aid] = d
                            vs = list(self.viewers)
                            mv = any(v.moonv == aid for v in vs) or self.vids.get(aid, 0) > 0   # TCP 로 보는 PC 도
                        if mv and ("gpu" in d or "top" in d):   # 고화질로 보는 PC 의 부하 — 멈칫하는 원인 찾기
                            log("보는 PC 부하", (self.agents.get(aid) or {}).get("name", aid), "CPU %s%%" % d.get("cpu"),
                                "램 %s%%" % d.get("ram"),
                                *(["그래픽 %s%%" % d.get("gpu"), "그래픽메모리 %s/%sMB" % (d.get("vram"), d.get("vram_t")),
                                   "압축 %s장 %sus" % (d.get("enc_fps"), d.get("enc_us"))] if "gpu" in d else []),
                                *(["그래픽메모리 전용 %sMB · 넘쳐서 램 %sMB" % (d.get("gm_ded"), d.get("gm_shr"))] if d.get("gm_ded") is not None else []),
                                *(["· 그래픽메모리 많이 씀: " + ", ".join(d["gpm"])] if d.get("gpm") else []),
                                "송출 우선순위 %s" % d.get("sp", "?"),
                                *(["· 많이 씀: " + ", ".join(d["top"])] if d.get("top") else []))
                        p = self.stat_payload()
                        for v in vs:
                            v.offer("_stat", T_STAT, p)
                    continue
                if typ == T_FILE:                          # 파일 일 결과 → 부탁한 바둑판에게만 (버리지 않게 따로 줄 세움)
                    try:
                        hdr, _ = file_unpack(body)
                    except Exception:
                        continue
                    with self.lock:
                        v = next((x for x in self.viewers if id(x) == hdr.get("v")), None)
                    if v:
                        v.offer(("_f", hdr.get("rid")), T_FILE, body)
                    continue
                if typ == T_CLIP:                          # 그 PC 에서 복사한 글 → 그 PC 를 크게 보는 바둑판 (없으면 모든 바둑판)
                    with self.lock:
                        vs = [v for v in self.viewers if v.focus == aid] or list(self.viewers)
                    for v in vs:
                        v.offer("_clip", T_CLIP, body)
                    continue
                if typ == T_CUR:                           # 마우스 모양 → 그 PC 를 크게 보는 바둑판만
                    p = self.thumb_payload(aid, body)
                    with self.lock:
                        vs = [v for v in self.viewers if v.focus == aid]
                    for v in vs:
                        v.offer("_cur", T_CUR, p)
                    continue
                if typ in (T_THUMB, T_BIG):
                    p = self.thumb_payload(aid, body)
                    with self.lock:
                        if typ == T_THUMB:
                            a["thumb"] = p
                        vs = [v for v in self.viewers if typ == T_THUMB or v.focus == aid]
                    for v in vs:
                        v.offer(aid if typ == T_THUMB else "_big", typ, p)
        finally:
            with self.lock:
                mine = a.get("sock") is c
                if mine:
                    a["online"], a["sock"] = False, None
            if mine:
                log("수신 끊김", aid)
                self.push_list()

    def run_ffget(self, c):
        """게임 PC 에 ffmpeg.exe 를 보낸다 — 이 PC 에 깔린 것을 xz 로 한 번 줄여 두고 (약 70MB) 그대로 흘려보냄."""
        import shutil, lzma
        xz = os.path.join(HERE, "ffmpeg_send.xz")
        with self.fflock:
            src = os.path.join(HERE, "ffmpeg.exe")
            src = src if os.path.exists(src) else os.path.realpath(shutil.which("ffmpeg") or "")
            if not src or not os.path.isfile(src):
                send_msg_raw = struct.pack(">Q", 0)
                c.sendall(send_msg_raw)
                return
            if not os.path.exists(xz) or os.path.getmtime(xz) < os.path.getmtime(src):
                log("ffmpeg 줄이는 중", src)
                with open(src, "rb") as fp:
                    data = lzma.compress(fp.read(), preset=1)
                with open(xz + ".part", "wb") as fp:
                    fp.write(data)
                os.replace(xz + ".part", xz)
        with self.ffsem:
            size = os.path.getsize(xz)
            c.settimeout(120)
            c.sendall(struct.pack(">Q", size))
            with open(xz, "rb") as fp:
                while True:
                    b = fp.read(1 << 20)
                    if not b:
                        break
                    c.sendall(b)
            log("ffmpeg 보냄", c.getpeername()[0], "%.0fMB" % (size / 1e6))

    def run_vview(self, c, h):
        """TCP 화면을 보고 싶은 바둑판 — 그 PC 에 "새 연결로 보내라"(T_VID) 하고, 그 연결이 오면 run_vsrc 가 이어 준다."""
        aid = str(h.get("aid") or "")[:64]
        with self.lock:
            a = self.agents.get(aid)
            sock, wl, name = (a.get("sock"), a["wlock"], a.get("name", aid)) if a else (None, None, aid)
        if not sock:
            return
        sid = secrets.token_hex(8)
        slot = {"c": c, "aid": aid, "name": name, "ev": threading.Event(), "done": threading.Event()}
        with self.lock:
            self.vpend[sid] = slot
        slot["active"] = int(h.get("rate") or 60) >= 30   # 미리 받기(느리게)는 '보는 중' 이 아님 — 그 PC 작은 그림은 계속
        req = {"sid": sid, "kbps": int(h.get("kbps") or 15000), "fps": int(h.get("fps") or 60),
               "rate": int(h.get("rate") or 60)}
        if h.get("w"):                                     # 1:1 화면 크기 줄이기 (CPU 압축일 때)
            req["w"] = max(640, min(3840, int(h["w"])))
        if h.get("way"):                                   # 시험용 찍기 방식
            req["way"] = str(h.get("way"))[:8]
        if h.get("prio") == 0:                             # 시험용: 게임 클라 양보 끔
            req["prio"] = 0
        try:
            with wl:
                send_msg(sock, T_VID, json.dumps(req).encode("utf-8"))
            ok = slot["ev"].wait(25)
        except Exception:
            ok = False
        with self.lock:
            self.vpend.pop(sid, None)
        if not ok:
            log("TCP 화면 안 옴", name)
            return
        slot["done"].wait()

    def run_vsrc(self, c, h):
        """수신 PC 가 보내는 TCP 화면을 기다리던 바둑판에 그대로 흘려보낸다 (버리지 않음 — TCP 가 회선에 맞춰 고르게)."""
        with self.lock:
            slot = self.vpend.pop(str(h.get("sid") or ""), None)
        if not slot:
            return
        v, aid, name = slot["c"], slot["aid"], slot["name"]
        slot["ev"].set()
        act = [slot.get("active", True)]

        def vact(d):
            with self.lock:
                self.vids[aid] = max(0, self.vids.get(aid, 0) + d)
            self.tell_focus(aid)
        if act[0]:
            vact(1)
        log("TCP 화면 시작", name, "" if act[0] else "(미리 받기)")
        c.settimeout(30)
        v.settimeout(30)

        def shut():
            for x in (c, v):
                try:
                    x.shutdown(socket.SHUT_RDWR)
                except Exception:
                    pass

        def watch():                                       # 바둑판의 조절 신호 → 수신 · 바둑판이 닫으면 수신 쪽도 끊어 압축을 멈추게
            while True:
                try:
                    typ, body = recv_msg(v)
                except socket.timeout:
                    continue
                except Exception:
                    break
                try:
                    if typ == T_VID:
                        on = int(json.loads(body.decode("utf-8")).get("fps") or 60) >= 30
                        if on != act[0]:
                            act[0] = on
                            vact(1 if on else -1)
                    send_msg(c, typ, body)
                except Exception:
                    break
            shut()
        threading.Thread(target=watch, daemon=True).start()
        n, t0 = 0, time.time()
        try:
            while True:
                b = c.recv(262144)
                if not b:
                    break
                v.sendall(b)
                n += len(b)
        except Exception:
            pass
        finally:
            shut()
            if act[0]:
                act[0] = False
                vact(-1)
            slot["done"].set()
            dt = max(0.1, time.time() - t0)
            log("TCP 화면 끝", name, "%.1f분 평균 %.1fMb/s" % (dt / 60, n * 8 / dt / 1e6))

    def push_update(self, v, ids=None):
        """중계 PC 에 있는 moonview.py 를 받을 수 있는 수신 PC 모두에 (ids 가 있으면 그 PC 들만) 보내고,
        결과를 보는 쪽에 알린다."""
        res = {"ver": "", "sent": [], "same": [], "old": [], "err": ""}
        try:
            with open(os.path.abspath(__file__), "rb") as f:
                code = f.read()
            res["ver"] = file_version(code) or ""
            compile(code, "moonview.py", "exec")
            if not res["ver"]:
                raise ValueError("버전 표시가 없음")
        except Exception as e:
            res["err"] = "서버 PC 의 프로그램 파일에 문제가 있어요 (%r)" % e
            code = None
        if code:
            with self.lock:
                targets = [(a["name"], a["sock"], a["wlock"], a.get("ver", "")) for k, a in self.agents.items()
                           if a.get("online") and a.get("sock") and (not ids or k in ids)]
            for name, sock, wl, ver in targets:
                if ver == res["ver"]:
                    res["same"].append(name)
                elif ver_tuple(ver) < ver_tuple(UPDATE_MIN):
                    res["old"].append(name)
                else:
                    try:
                        with wl:
                            send_msg(sock, T_UPDATE, code)
                        res["sent"].append(name)
                    except Exception:
                        res["old"].append(name)
        log("모두 업데이트", res["ver"], "보냄 %d / 이미 최신 %d / 옛 버전 %d" % (
            len(res["sent"]), len(res["same"]), len(res["old"])), res["err"])
        if v is None:                                      # 사이트 자동 업데이트 — 알릴 바둑판 없음
            return res
        res["view"] = bool(code) and not ids and v.ver != res["ver"] and ver_tuple(v.ver) >= ver_tuple(VIEW_UPDATE_MIN)
        res["one"] = bool(ids)
        v.offer("_upd", T_UPDATE, json.dumps(res, ensure_ascii=False).encode("utf-8"))
        if res["view"]:                                    # 누른 바둑판도 새 버전으로
            v.offer("_vupd", T_VUPDATE, code)
        return res

    def update_now(self, v, ids=None):
        """[모두 업데이트] — 30분 확인을 기다리지 않고 사이트에서 최신을 바로 받아 나눈다 (12-15 사용자).
        사이트에 더 새것이 없으면 이 PC 에 있는 것을 옛 버전 PC 들에 나눈다."""
        if not ids:
            try:
                self.site_check(v)                         # 새것을 받았으면 나눠 주고 중계를 다시 켠다 (돌아오지 않음)
            except Exception as e:
                log("모두 업데이트: 사이트 확인 실패", repr(e)[:160])
        self.push_update(v, ids)

    def site_loop(self):
        """사이트 자동 업데이트: 30분마다 사이트에 새 버전이 있나 보고, 있으면 받아 나눠 준 뒤 중계도 다시 켠다.
        업데이트 때 꺼져 있던 PC 는 다음 번에 옛 버전이면 마저 보낸다."""
        import random
        if not self.cfg.get("site_update", True):
            log("사이트 자동 업데이트 꺼 둠 (moonview.json site_update)")
            return
        time.sleep(60)
        while True:
            try:
                self.site_check()
            except Exception as e:
                log("사이트 업데이트 확인 실패", repr(e)[:160])
            try:
                with self.lock:
                    stale = {k for k, a in self.agents.items() if a.get("online") and a.get("sock")
                             and a.get("ver") != VERSION and ver_tuple(a.get("ver", "")) >= ver_tuple(UPDATE_MIN)}
                if stale:
                    self.push_update(None, stale)
            except Exception as e:
                log("옛 버전 PC 업데이트 실패", repr(e)[:160])
            time.sleep(1800 + random.random() * 600)

    def ts_expiry_loop(self):
        """메인 PC 설치 때 받아 둔 Tailscale 키(cfg ts_api — 이 PC·이 윈도우 계정에서만 풀림)로
        문뷰에 붙은 PC 들의 Tailscale 로그인 만료(180일)를 끈다. 문뷰와 상관없는 기기는 건드리지 않는다.
        키가 만료되면(최대 90일) 멈춘다 — 그 뒤에 붙는 PC 는 Tailscale 관리 화면에서 직접 끈다."""
        import urllib.request, urllib.error
        enc = self.cfg.get("ts_api")
        if not enc:
            return
        try:
            tok = dpapi(base64.b64decode(enc), False).decode("ascii").strip()
        except Exception as e:
            log("Tailscale 키 풀기 실패", repr(e)[:120])
            return
        api = "https://api.tailscale.com/api/v2/"
        hdr = {"Authorization": "Basic " + base64.b64encode((tok + ":").encode("ascii")).decode("ascii"),   # 공식 클라이언트와 같은 방식
               "User-Agent": "MoonViewer/" + VERSION}
        done = set()
        time.sleep(30)
        while True:
            wait = 600
            try:
                with self.lock:
                    mine = {a.get("addr") for a in self.agents.values() if a.get("addr")} | set(self.vaddrs)
                mine.add(tailscale_ip())
                mine.discard("")
                req = urllib.request.Request(api + "tailnet/-/devices", headers=hdr)
                devs = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8")).get("devices") or []
                for d in devs:
                    if d.get("keyExpiryDisabled") or d.get("id") in done or not mine & set(d.get("addresses") or []):
                        continue
                    req = urllib.request.Request(api + "device/%s/key" % d["id"], method="POST",
                                                 data=json.dumps({"keyExpiryDisabled": True}).encode("utf-8"),
                                                 headers=dict(hdr, **{"Content-Type": "application/json"}))
                    urllib.request.urlopen(req, timeout=30).read()
                    done.add(d["id"])
                    log("Tailscale 만료 끔", d.get("hostname") or d.get("name") or d["id"])
            except urllib.error.HTTPError as e:
                if e.code in (401, 403):
                    log("Tailscale 키가 만료됨 — 이제 새로 붙는 PC 의 만료는 Tailscale 관리 화면에서 직접 끄세요"
                        " (메인 PC 설치를 다시 하면 새 키를 넣을 수 있음)")
                    return
                log("Tailscale 만료 끄기 실패", e.code)
                wait = 1800
            except Exception as e:
                log("Tailscale 만료 끄기 실패", repr(e)[:120])
                wait = 1800
            time.sleep(wait)

    def site_check(self, v=None):
        import subprocess
        got = site_latest(self.cfg)
        if not got:
            return
        ver, code = got
        path = site_write(code)
        log("사이트에서 새 버전 받음", VERSION, "→", ver, "— 내 PC 들에 나눠 주고 중계도 다시 켠다")
        r = self.push_update(v)                            # [모두 업데이트] 로 불렸으면 누른 바둑판에 결과도
        log("사이트 업데이트 나눔", "보냄 %d / 이미 최신 %d / 옛 버전 %d" % (len(r["sent"]), len(r["same"]), len(r["old"])))
        with self.lock:
            vs = list(self.viewers)
        for v in vs:                                       # 켜져 있는 바둑판도 새 버전으로
            if v.ver != ver and ver_tuple(v.ver) >= ver_tuple(VIEW_UPDATE_MIN):
                v.offer("_vupd", T_VUPDATE, code)
        time.sleep(5)
        subprocess.Popen([sys.executable, path] + sys.argv[1:], cwd=os.path.dirname(path),
                         creationflags=0x00000008 | 0x00000200, close_fds=True)
        os._exit(0)

    def run_viewer(self, c, addr, ver=""):
        v = VConn(c)
        v.ver = ver
        c.settimeout(None)
        with self.lock:
            self.viewers.append(v)
            thumbs = [(k, a["thumb"]) for k, a in self.agents.items() if a.get("thumb")]
        log("보는 쪽 붙음", addr[0], "바둑판 버전", ver)
        with self.lock:
            self.vaddrs.add(addr[0])
        v.offer("_list", T_LIST, self.list_payload())
        v.offer("_stat", T_STAT, self.stat_payload())
        v.offer("_mon", T_MON, self.mon_payload())
        v.offer("_spot", T_SPOT, json.dumps({"list": self.spots}, ensure_ascii=False).encode("utf-8"))   # 없으면 null — 바둑판이 제 것을 올린다
        for k, p in thumbs:
            v.offer(k, T_THUMB, p)
        try:                                               # 옛 바둑판이 붙으면 중계의 새 판을 보내 스스로 바꾸게 (회사 바둑판이 .37 에 멈춰 있었음)
            with open(os.path.abspath(__file__), "rb") as f:
                code = f.read()
            fv = file_version(code) or ""
            if ver and ver_tuple(VIEW_UPDATE_MIN) <= ver_tuple(ver) < ver_tuple(fv):
                compile(code, "moonview.py", "exec")
                v.offer("_vupd", T_VUPDATE, code)
                log("옛 바둑판에 새 판 보냄", addr[0], ver, "→", fv)
        except Exception as e:
            log("옛 바둑판 업데이트 실패", repr(e)[:120])
        threading.Thread(target=v.pump, daemon=True).start()
        try:
            while not v.dead:
                typ, body = recv_msg(c)
                if typ == T_INPUT:                         # 큰 창에서 한 조작 → 그 PC 로 그대로
                    f = json.loads(body.decode("utf-8"))
                    with self.lock:
                        a = self.agents.get(str(f.pop("id", "")))
                        sock, wl = (a.get("sock"), a["wlock"]) if a else (None, None)
                    if sock:
                        try:
                            with wl:
                                send_msg(sock, T_INPUT, json.dumps(f).encode("utf-8"))
                        except Exception:
                            pass
                elif typ == T_DIAG:                        # 바둑판의 고화질 끊김 상태 — 기록만
                    txt = body.decode("utf-8", "replace")
                    if txt.startswith("기록\n"):              # 먼 바둑판의 기록 통째 → moonview_view_<주소>.log
                        try:
                            fp = os.path.join(HERE, "moonview_view_%s.log" % addr[0])
                            if os.path.exists(fp) and os.path.getsize(fp) > 3_000_000:
                                os.replace(fp, fp + ".old")
                            with open(fp, "a", encoding="utf-8") as f:
                                f.write(txt[3:].rstrip("\n") + "\n")
                        except Exception as e:
                            log("바둑판 기록 받기 실패", repr(e)[:120])
                    else:
                        log("고화질 상태", addr[0], txt[:400])
                elif typ == T_FILE:                        # 파일 주고받기 → 그 PC 로 (돌려줄 바둑판 표시를 붙여)
                    try:
                        hdr, data = file_unpack(body)
                    except Exception:
                        continue
                    with self.lock:
                        a = self.agents.get(str(hdr.pop("id", "")))
                        sock, wl = (a.get("sock"), a["wlock"]) if a else (None, None)
                    hdr["v"] = id(v)
                    try:
                        if not sock:
                            raise OSError
                        with wl:
                            send_msg(sock, T_FILE, file_pack(hdr, data))
                    except Exception:
                        v.offer(("_f", hdr.get("rid")), T_FILE,
                                file_pack({"rid": hdr.get("rid"), "err": "그 PC 가 지금 연결돼 있지 않습니다"}))
                elif typ == T_SPOT:                        # [자리 단추] 바뀜 — 기억하고 모든 바둑판에 (보낸 바둑판 포함)
                    try:
                        lst = spot_norm(json.loads(body.decode("utf-8")).get("list"))
                    except Exception as e:
                        log("자리 단추 받기 오류", repr(e)[:120])
                        continue
                    with self.lock:
                        self.spots = lst
                        vs = list(self.viewers)
                    save_cfg_items({"spots": lst})
                    log("자리 단추 바뀜 — 바둑판 %d개에 보냄" % len(vs), addr[0])
                    p = json.dumps({"list": lst}, ensure_ascii=False).encode("utf-8")
                    for v2 in vs:
                        v2.offer("_spot", T_SPOT, p)
                elif typ == T_RENAME:                      # [번호·이름 바꾸기]
                    try:
                        self.rename(body)
                    except Exception as e:
                        log("번호·이름 바꾸기 오류", repr(e)[:160])
                elif typ == T_UPDATE:                      # [모두 업데이트] (몸통에 ids 가 있으면 그 PC 만)
                    ids = None
                    try:
                        ids = set(json.loads(body.decode("utf-8")).get("ids") or []) or None if body else None
                    except Exception:
                        ids = None
                    threading.Thread(target=self.update_now, args=(v, ids), daemon=True).start()
                elif typ == T_MON:                         # [모니터링 화면 설정] — 모든 수신 PC 에 바로
                    f = json.loads(body.decode("utf-8"))
                    ms, q = int(f.get("ms") or 0), int(f.get("q") or 0)
                    self.mon = {"ms": max(50, min(5000, ms)) if ms else 0, "q": max(10, min(100, q)) if q else 0}
                    save_cfg_items({"mon_ms": self.mon["ms"], "mon_q": self.mon["q"]})
                    log("모니터링 화면 설정", self.mon)
                    p = self.mon_payload()
                    with self.lock:
                        ags = [(a["sock"], a["wlock"]) for a in self.agents.values() if a.get("sock")]
                        vs = list(self.viewers)
                    for sock, wl in ags:
                        try:
                            with wl:
                                send_msg(sock, T_MON, p)
                        except Exception:
                            pass
                    for v2 in vs:
                        v2.offer("_mon", T_MON, p)
                elif typ == T_FOCUS:                       # "이 PC 크게 볼래" / "그만"
                    f = json.loads(body.decode("utf-8"))
                    old = v.focus
                    v.focus = str(f.get("id") or "")[:64] or None
                    v.focus_w = max(0, min(BIG_MAXW, int(f.get("w") or 0)))
                    v.focus_crop = bool(f.get("crop"))
                    for k in {old, v.focus} - {None}:
                        self.tell_focus(k)
                elif typ == T_MOONV:                       # 고화질로 보는 PC 바뀜
                    old, v.moonv = v.moonv, body.decode("utf-8", "replace")[:64] or None
                    log("고화질로 보는 PC", addr[0], v.moonv or "-")
                    for k in {old, v.moonv} - {None}:
                        self.tell_focus(k)
        finally:
            v.dead = True
            with v.cv:
                v.cv.notify()
            with self.lock:
                if v in self.viewers:
                    self.viewers.remove(v)
            for k in {v.focus, v.moonv} - {None}:
                self.tell_focus(k)
            log("보는 쪽 끊김", addr[0])


# ───────────────────────── 수신 ─────────────────────────
def to_jpeg(img, w, q):
    from PIL import Image
    if img.width != w:
        img = img.resize((w, max(1, img.height * w // img.width)), Image.BILINEAR, reducing_gap=2.0)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=q)
    return buf.getvalue()


AV_TRY, AV_OK, AV_BLOCK = [0.0], [False], [False]


def av_blocked(e):
    """윈도우 '스마트 앱 컨트롤' 같은 앱 제어 정책이 PyAV 의 dll 을 막는 PC (12-13 no3) — 불러 볼 때마다
    '이 앱의 일부가 차단되었습니다' 알림이 떠서, 이번 실행 동안은 다시 불러 보지 않는다 (그 뒤 import av 는 dll 을 건드리지 않고 바로 ImportError)."""
    t = str(e).lower()
    if "제어 정책" in t or "control policy" in t:
        if not AV_BLOCK[0]:
            log("PyAV 를 윈도우 앱 제어(스마트 앱 컨트롤)가 막음 — 이번 실행 동안 다시 불러 보지 않음", repr(e)[:200])
        AV_BLOCK[0] = True
        sys.modules["av"] = None
    return AV_BLOCK[0]


def ensure_av():
    """TCP 화면에 쓰는 PyAV(동영상 압축·풀기) — 없으면 pip 로 깐다 (약 40MB, 10분에 한 번만 시도)."""
    if AV_BLOCK[0]:
        return False
    try:
        import av  # noqa: F401
        AV_OK[0] = True
        return True
    except ImportError as e:
        if av_blocked(e):
            return False
    if time.time() - AV_TRY[0] < 600:
        return False
    AV_TRY[0] = time.time()
    import subprocess, importlib, site
    py = os.path.join(os.path.dirname(sys.executable), "python.exe")
    py = py if os.path.exists(py) else sys.executable
    out = ""
    for extra in ([], ["--user"]):
        try:
            r = subprocess.run([py, "-m", "pip", "install", "--disable-pip-version-check", "-q", "av"] + extra,
                               capture_output=True, text=True, creationflags=0x08000000, timeout=900)
            out = (r.stderr or r.stdout or "").strip()[-200:]
            if r.returncode == 0:
                break
        except Exception as e:
            out = repr(e)
    try:
        site.addsitedir(site.getusersitepackages())
    except Exception:
        pass
    importlib.invalidate_caches()
    try:
        import av  # noqa: F401
        log("PyAV 설치됨", av.__version__)
        AV_OK[0] = True
        return True
    except ImportError as e:
        if not av_blocked(e):
            log("PyAV 설치 실패", out, "· 불러오기 오류:", repr(e)[:300])
        return False


SDL_TRY = [0.0]


def ensure_sdl():
    """바둑판이 큰 화면을 그래픽카드로 그리는 데 쓰는 SDL2 — 없으면 pip 로 깐다 (약 3MB, 10분에 한 번만 시도)."""
    import warnings
    for n in range(2):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                import sdl2  # noqa: F401
            return True
        except Exception as e:
            if n or time.time() - SDL_TRY[0] < 600:
                log("그래픽카드 그리기(SDL2) 못 불러옴", repr(e)[:150])
                return False
        SDL_TRY[0] = time.time()
        import subprocess, importlib
        py = os.path.join(os.path.dirname(sys.executable), "python.exe")
        py = py if os.path.exists(py) else sys.executable
        for extra in ([], ["--user"]):
            try:
                r = subprocess.run([py, "-m", "pip", "install", "--disable-pip-version-check", "-q", "pysdl2", "pysdl2-dll"] + extra,
                                   capture_output=True, text=True, creationflags=0x08000000, timeout=600)
                if r.returncode == 0:
                    break
            except Exception:
                pass
        importlib.invalidate_caches()
    return False


# forced-idr: 키 장을 달라고 하면 처음부터 풀 수 있는 IDR(+SPS) 로 — 그냥 I 장이면 중간에 붙은 바둑판(나눠 받기)이 못 푼다 (12-16)
VID_ENC = [("h264_nvenc", {"preset": "p1", "tune": "ull", "rc": "cbr", "zerolatency": "1", "delay": "0", "forced-idr": "1"}),
           ("h264_amf", {"usage": "ultralowlatency", "rc": "cbr", "quality": "speed", "forced_idr": "1"}),
           ("h264_qsv", {"preset": "veryfast", "async_depth": "1", "forced_idr": "1"}),
           ("h264_mf", {"rate_control": "cbr", "scenario": "display_remoting", "hw_encoding": "1"}),
           ("libx264", {"preset": "ultrafast", "tune": "zerolatency"})]
VID_LIVE = [0]
VID_NOPRIO = [False]                                       # 시험용: 보는 동안 게임 클라 양보를 끈다 (전후 비교)
VID_CTLS = []                                              # 지금 보내는 TCP 화면들의 속도 손잡이


def vid_one_high(ctl):
    """한 PC 에서 '보는 중(빠르게)' 은 하나만 — 화면 찍기(AMD 찍기·ddagrab)는 한 번에 하나만 열려서, 둘이 겹치면 새 쪽이
    못 열고 느린 방식으로 떨어졌다 (12-13 no5 실측). 새로 빠르게 된 쪽만 남기고 나머지는 미리 받기(1초 1장)로 내린다."""
    if ctl["rate"] < 30:
        return
    for c in list(VID_CTLS):
        if c is not ctl and c["rate"] >= 30:
            c["rate"] = 1
            c["ev"].set()


VID_DDA = [0]                                              # 이 프로그램 안에 열려 있는 PyAV 화면 찍기 수 (한 번에 하나만 열 수 있다)


def vid_prio(on):
    """TCP 화면을 보내는 동안 이 프로그램을 '높음' — CPU(SetPriorityClass) + 그래픽카드 일 순서(D3DKMT, Sunshine 과 같은 방법).
    게임이 CPU·그래픽카드를 꽉 쓰면 찍기·압축이 뒤로 밀려 1초에 20장대로 떨어졌다 (12-12 no2 23장)."""
    import ctypes
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    hp = ctypes.c_void_p(k.GetCurrentProcess())
    try:
        k.SetPriorityClass(hp, 0x8000 if on else 0x20)     # ABOVE_NORMAL / NORMAL — HIGH 는 절전 풀 때 게임 CPU 를 빼앗을 수 있어서
    except Exception:
        pass
    try:
        ctypes.windll.gdi32.D3DKMTSetProcessSchedulingPriorityClass(hp, 4 if on else 2)   # HIGH / NORMAL
    except Exception:
        pass


FF = {"enc": None, "bad": {}}                              # bad: 안 된 압축기 → 그때 시각 (5분 동안은 다시 안 해 봄)
FF_SRC = {"dda": "ddagrab=output_idx=0:framerate=%d:draw_mouse=0",                 # 화면 찍기 방식 (시험으로 고른다)
          "dda0": "ddagrab=output_idx=0:framerate=%d:draw_mouse=0:dup_frames=0",   # 그래픽 메모리가 모자란 PC: 바뀐 그림만 찍어 압축 (12-14 1660S 버퍼링)
          "ddadl": "ddagrab=output_idx=0:framerate=%d:draw_mouse=0,hwdownload,format=bgra",
          "gfx": "gfxcapture=monitor_idx=0:capture_cursor=0:max_framerate=%d",
          "dda12": "ddagrab=output_idx=0:framerate=%d:draw_mouse=0,scale_d3d11=format=nv12",   # 그래픽카드 안에서 nv12 로 바꿔 넘김 (AMD 는 bgra 를 바로 못 받아 error 18)
          "amf": "vsrc_amf=monitor_index=0:framerate=%d,vpp_amf=format=nv12:in_color_range=2:out_color_range=1",
          "amfq": "vsrc_amf=monitor_index=0:framerate=%d,vpp_amf=format=nv12:in_color_range=2:out_color_range=1"}   # 시험: AMD 화질 설정 비교용   # 보통 영상 밝기 범위로 바꿔 넘김 — 그대로 넘기면 어두운 데는 더 어둡게·밝은 데는 더 밝게 보였다 (12-13 no5 '훨씬 어두움', 바꾼 뒤 옛 방식과 밝기 같음)   # AMD 전용 찍기 — 찍기부터 압축까지 AMD 안에서 (ffmpeg 9)
FF_OPTS = {"h264_nvenc": ["-preset", "p1", "-tune", "ull", "-rc", "vbr", "-zerolatency", "1", "-delay", "0"],
           "h264_amf": ["-usage", "ultralowlatency", "-rc", "vbr_peak", "-quality", "balanced"]}
FF_PEAK = 1.4    # 가변 속도(VBR): 평균은 정한 속도, 순간 최고는 1.4배까지 — 12-13 실측(같은 15Mb): 화면이 가만할 땐 속도를 반만 쓰고(15→6.5Mb)
                 # 화질은 더 좋고(48.5→49.9dB), 열 때 첫 장 화질 40→44dB (CBR 은 열자마자 0.5초쯤 네모가 보였다 — 사용자 '치지직')


FF_OPTS_Q = ["-usage", "ultralowlatency", "-rc", "cbr", "-quality", "balanced"]   # 시험: 옛 CBR 비교용


def av_quick():
    """PyAV 가 깔려 있으면 불러 둔다 (깔기는 하지 않음)."""
    if not AV_OK[0]:
        try:
            import av  # noqa: F401
            AV_OK[0] = True
        except Exception as e:
            av_blocked(e)
    return AV_OK[0]


def ff_path():
    """그래픽카드 안에서 바로 압축할 ffmpeg.exe (moonview.py 옆) — 없으면 None."""
    p = os.path.join(HERE, "ffmpeg.exe")
    return p if os.path.exists(p) else None


def ensure_ff(cfg):
    """ffmpeg.exe 가 없으면 중계 PC 에서 받아 온다 (중계 PC 에 깔린 것을 xz 로 줄여 보냄, 약 70MB — 인터넷에서 받지 않음)."""
    if ff_path():
        return True
    import lzma
    s, part = None, os.path.join(HERE, "ffmpeg.exe.part")
    try:
        s = socket.create_connection((cfg["hub"], cfg["port"]), timeout=15)
        send_msg(s, T_HELLO, json.dumps({"role": "ffget", "token": cfg["token"]}).encode("utf-8"))
        s.settimeout(120)
        (size,) = struct.unpack(">Q", recv_exact(s, 8))
        if not size:
            log("ffmpeg 못 받음 — 중계 PC 에 없음")
            return False
        dec, got = lzma.LZMADecompressor(), 0
        with open(part, "wb") as fp:
            while got < size:
                b = s.recv(min(1 << 20, size - got))
                if not b:
                    raise ConnectionError("끊김")
                got += len(b)
                fp.write(dec.decompress(b))
        import subprocess
        r = subprocess.run([part, "-hide_banner", "-version"], capture_output=True, creationflags=0x08000000, timeout=30)
        if r.returncode != 0:
            raise ValueError("ffmpeg 실행 안 됨")
        os.replace(part, os.path.join(HERE, "ffmpeg.exe"))
        log("ffmpeg 받음 (그래픽카드 안에서 바로 압축)", "%.0fMB" % (size / 1e6))
        return True
    except Exception as e:
        log("ffmpeg 받기 실패", repr(e)[:120])
        try:
            os.remove(part)
        except Exception:
            pass
        return False
    finally:
        if s:
            try:
                s.close()
            except Exception:
                pass


class FFStream:
    """ffmpeg: 화면 찍기(ddagrab) → 그래픽카드 압축을 그래픽카드 안에서 끝낸다 (CPU 로 꺼내지 않음 — Sunshine 과 같은 길).
    12-12 집 실측: CPU 코어 1개의 27% → 7%, 1초 59장. 출력은 FLV(장마다 길이가 붙음)로 받아 Annex-B 한 장씩으로 바꾼다."""

    def __init__(self, enc, fps, kbps, src="dda"):
        import subprocess, queue, collections
        self.enc, self.q, self.ready, self.dead, self.src = enc, queue.Queue(8), False, False, src
        self.err = collections.deque(maxlen=8)
        pk = kbps if src == "amfq" else int(kbps * FF_PEAK)
        cmd = [ff_path(), "-hide_banner", "-loglevel", "error", "-nostdin", "-f", "lavfi",
               "-i", FF_SRC[src] % fps, "-c:v", enc] + (FF_OPTS_Q if src == "amfq" else FF_OPTS[enc]) + [
               "-b:v", "%dk" % kbps, "-maxrate", "%dk" % pk, "-bufsize", "%dk" % (pk // 2), "-g", str(fps * 60), "-bf", "0",
               "-flush_packets", "1", "-flvflags", "no_duration_filesize", "-an", "-f", "flv", "-"]
        self.p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                                  creationflags=0x08000000 | 0x8000, bufsize=0)   # 창 없음 · 보통보다 높음
        threading.Thread(target=self._rd, daemon=True).start()
        self.er_th = threading.Thread(target=self._er, daemon=True)
        self.er_th.start()

    def _er(self):
        try:
            for ln in self.p.stderr:
                self.err.append(ln.decode("utf-8", "replace").strip()[:160])
        except Exception:
            pass

    def _get(self, n):
        b = b""
        while len(b) < n:
            c = self.p.stdout.read(n - len(b))
            if not c:
                raise EOFError
            b += c
        return b

    def _rd(self):
        hdr = b""
        try:
            self._get(13)                                  # FLV 머리 9 + 앞 꼬리 4
            while True:
                th = self._get(11)
                data = self._get(int.from_bytes(th[1:4], "big"))
                self._get(4)
                if th[0] != 9 or len(data) < 5:            # 화면(9)만
                    continue
                key, pt, r = (data[0] >> 4) == 1, data[1], data[5:]
                if pt == 0:                                # 설정(SPS·PPS) — 키 장마다 앞에 붙인다
                    o, out = 6, b""
                    for _ in range(r[5] & 0x1F):
                        n = int.from_bytes(r[o:o + 2], "big")
                        out += b"\0\0\0\1" + r[o + 2:o + 2 + n]
                        o += 2 + n
                    for _ in range(r[o]):
                        n = int.from_bytes(r[o + 1:o + 3], "big")
                        out += b"\0\0\0\1" + r[o + 3:o + 3 + n]
                        o += 2 + n
                    hdr = out
                    continue
                if pt != 1:
                    continue
                o, out = 0, bytearray()
                while o + 4 <= len(r):                     # 길이 4바이트 + 조각 → 시작 표시 + 조각
                    n = int.from_bytes(r[o:o + 4], "big")
                    out += b"\0\0\0\1" + r[o + 4:o + 4 + n]
                    o += 4 + n
                if not self.ready:
                    if not key:
                        continue
                    self.ready = True
                self.q.put((key, (hdr if key else b"") + bytes(out)))
        except Exception:
            pass
        self.dead = True
        try:
            self.q.put_nowait(None)
        except Exception:
            pass

    def gpu_high(self):
        """그래픽카드 일 순서 '높음' (게임이 꽉 써도 찍기·압축이 밀리지 않게) — ffmpeg 가 그래픽카드를 잡은 뒤에야 된다 (그 전엔 거부, 12-12 실측)."""
        try:
            import ctypes
            k = ctypes.windll.kernel32
            k.OpenProcess.restype = ctypes.c_void_p
            h = k.OpenProcess(0x0200 | 0x0400, False, self.p.pid)
            if h:
                ctypes.windll.gdi32.D3DKMTSetProcessSchedulingPriorityClass(ctypes.c_void_p(h), 4)
                k.CloseHandle(ctypes.c_void_p(h))
        except Exception:
            pass

    def kill(self):
        self.dead = True
        try:
            self.p.kill()
        except Exception:
            pass


FF_SRC_FOR = {"h264_amf": "amf"}                        # AMD: 찍기(ddagrab)의 그림을 AMF 가 못 받는다(error 18) — AMD 자체 찍기로 (12-13 no7 실측 52→57장/초, CPU 로 안 꺼냄)


def ff_reap(th, res):
    """켜지던 중에 버린 그래픽카드 직접 압축을 다 켜진 뒤 끈다. 예전엔 그대로 남아 혼자 계속 찍고 압축했다 —
    바쁜 PC 는 켜는 데 10초쯤 걸려 그새 다른 PC 로 넘어가면 생겼고, 그래픽 메모리 200MB 씩 더 잡았다 (12-13 no9: 세션 하나에 ffmpeg 2개 402MB)."""
    def go():
        th.join()
        f = res.get("f")
        if f:
            f.kill()
            log("켜지다 버린 그래픽카드 직접 압축 끔")
    threading.Thread(target=go, daemon=True).start()


def ff_key(enc, src="dda"):
    """'안 되는 것' 기록 이름 — 찍기 방식이 다르면 따로 (옛 기록 'h264_amf' = ddagrab+AMF 가 안 된 것)."""
    src = FF_SRC_FOR.get(enc, src) if src in ("dda", "dda0") else src
    return enc if src == "dda" else "%s@%s" % (enc, src)


def ff_brief(f):
    """잠깐 못 연 것 (다시 해 보면 되는 것) — AMD 찍기가 앞 찍기가 덜 풀려 못 열 때 등.
    AMD 찍기는 AMD 가 아닌 PC('amfrt64.dll failed')만 '영영 안 됨' — 오류 글이 늦게 와서 빈 채로 보고 영영 안 됨으로 적은 적이 있다 (12-13 no5)."""
    if not f.dead:
        return False
    th = getattr(f, "er_th", None)
    if th:
        th.join(0.5)                                       # 오류 글을 다 읽을 때까지 잠깐
    if f.src == "amf":
        return not any("amfrt64" in e for e in f.err)
    return any("initialize capture component" in e for e in f.err)


HWP = {}
LOWV = {"t": 0.0, "v": False}


FULLV = {"t": 0.0, "v": False}


def vram_full():
    """그래픽 메모리가 92% 넘게 찼고 CPU 는 여유(80% 미만)인 PC — 1:1 화면을 그래픽카드 압축기 대신 CPU 로 압축한다.
    12-14 no17: 8GB 중 7.6GB 찬 채 절전을 풀자 게임 화면이 1초 5~26번만 바뀜 (12-13 no9 실측: CPU 압축이 더 부드러웠다). 1분마다 다시 본다."""
    if time.time() - FULLV["t"] < 60:
        return FULLV["v"]
    first = not FULLV["t"]
    FULLV["t"] = time.time()
    if not first:                                          # 다시 재는 건 뒤에서 — 재는 0.5초 동안 1:1 화면 보내기가 멈췄다 (1분마다 0.5초 멈춤 · F7·F8 순간 멈춤, 12-15)
        threading.Thread(target=vram_measure, daemon=True).start()
        return FULLV["v"]
    vram_measure()
    return FULLV["v"]


def vram_measure():
    try:
        import ctypes
        tot = hw_names(HWP).get("g_tot") or 0
        used = (gpu_mem() or {}).get("ded", 0) / 1024
        k = ctypes.windll.kernel32
        FT = ctypes.c_ulonglong

        def st_():
            i, kk, uu = FT(), FT(), FT()
            k.GetSystemTimes(ctypes.byref(i), ctypes.byref(kk), ctypes.byref(uu))
            return i.value, kk.value + uu.value
        a = st_()
        time.sleep(0.25)
        b = st_()
        cpu = 100 * (1 - (b[0] - a[0]) / max(1, b[1] - a[1]))
        v = bool(tot) and used >= tot * 0.92                # CPU 조건은 뺌 — no17(CPU 87~95%)이 그래픽카드 압축에 남아 1초 3~18장 (CPU 압축 땐 30장·멈춤 0.04초). CPU 가 90% 넘으면 15장으로 물러나니 게임을 크게 안 막는다 (12-14)
        if v != FULLV["v"]:
            log("그래픽 메모리 %.1f/%dGB · CPU %.0f%% →" % (used, tot, cpu), "1:1 화면 CPU 압축" if v else "그래픽카드 압축")
        FULLV["v"] = v
    except Exception:
        FULLV["v"] = False


def low_vram():
    """그래픽 메모리가 6GB 이하이고 85% 넘게 찬 PC (1660S·1060·1650 — 12-14 사용자 '버퍼링에 고생중'). 1분마다 다시 본다.
    이런 PC 는 화면이 안 바뀐 순간에도 1초 60번 같은 그림을 찍어 압축하던 것을 바뀐 그림만 하게 한다 (화질·크기는 그대로)."""
    if time.time() - LOWV["t"] < 60:
        return LOWV["v"]
    LOWV["t"] = time.time()
    try:
        tot = hw_names(HWP).get("g_tot") or 0
        used = (gpu_mem() or {}).get("ded", 0) / 1024
        LOWV["v"] = bool(tot) and tot <= 6 and used >= tot * 0.85
    except Exception:
        LOWV["v"] = False
    return LOWV["v"]


def ff_src():
    return "dda0" if low_vram() else "dda"


def ff_start(fps, kbps, src="dda", wait=4):
    """그래픽카드 직접 압축 시작 — 첫 키 장이 나오면 돌려준다 (4초 안에 안 나오면 다음 압축기, 둘 다 안 되면 None)."""
    if not ff_path():
        return None
    never = ff_never()
    for enc in ([FF["enc"]] if FF["enc"] else []) + [e for e in FF_OPTS if e != FF["enc"]]:
        key = ff_key(enc, src)
        if time.time() - FF["bad"].get(key, 0) < 300 or key in never:
            continue
        for k in range(6):                                 # AMD 찍기는 앞 찍기가 덜 풀려 'Failed to initialize capture component' 가 날 때가 있어 몇 번 더 (12-13 no4)
            f = FFStream(enc, fps, kbps, FF_SRC_FOR.get(enc, src) if src in ("dda", "dda0") else src)
            t0 = time.time()
            while not f.ready and not f.dead and time.time() - t0 < wait:
                time.sleep(0.02)
            if f.ready or not f.dead or k == 5 or not ff_brief(f):
                break
            log("AMD 찍기 다시", k + 1, " / ".join(f.err)[:120])
            f.kill()
            time.sleep(0.5)
        if f.ready:
            FF["enc"] = enc
            f.gpu_high()
            return f
        f.kill()
        FF["bad"][key] = time.time() - (0 if f.dead and not ff_brief(f) else 240)   # 바빠서 늦은 것·잠깐 못 연 것은 1분 뒤 다시 (죽은 것은 5분)
        if f.dead and time.time() - t0 < 3 and not ff_brief(f):   # 바로 죽음 = 이 PC 에서는 안 되는 것 (바빠서 늦은 것·잠깐 못 연 것과 구별)
            ff_never_add(key)
        log("그래픽카드 직접 압축 안 됨", enc, "바로 죽음" if f.dead else "늦음", " / ".join(f.err))
    return None


FF_NEVER = os.path.join(HERE, "moonview_ffnever.json")


def ff_never():
    try:
        with open(FF_NEVER) as fp:
            return set(json.load(fp))
    except Exception:
        return set()


def ff_never_add(enc):
    try:
        old = ff_never()                                   # 먼저 읽고 연다 — 예전엔 "w" 로 비운 뒤 읽어 늘 마지막 하나만 남았다 (그래서 안 되는 압축기를 매번 다시 켜 봄)
        with open(FF_NEVER, "w") as fp:
            json.dump(sorted(old | {enc}), fp)
    except Exception:
        pass


# ───────────────────────── UDP 화면 (파섹처럼) ─────────────────────────
# 게임 PC → 바둑판으로 영상 조각을 바로(Tailscale 직접 길) 보낸다. 중계 PC 는 시작 약속만 이어 주고 영상은 안 거친다.
# TCP 는 조각 하나가 빠지면 뒤 화면을 전부 세우고 기다리지만, 여기선 빠진 조각만 다시 달라고 하고(0.05초마다),
# 0.35초 안에 못 받으면 그 장을 버리고 새 키 장을 받는다. UDP 길이 안 열리면(방화벽 등) 지금처럼 TCP 로 그대로.
# 소켓은 bind 하지 않고 connect 만 한다 — 상대에게 먼저 보내 놓아야 방화벽이 답을 들여보내고, 방화벽 허락 창도 안 뜬다.
VU_H = struct.Struct("!2s8sBIHHB")      # 표시 'MV' · 열쇠 · 종류 · 장 번호 · 조각 번호 · 조각 수 · 키 장
VU_CH = 1100                             # 조각 크기 — Tailscale 한 덩이(1280) 안에 들어가게
VU_HELLO, VU_DATA, VU_NACK, VU_ACK, VU_IDR, VU_INP = 0, 1, 2, 3, 4, 5   # VU_INP: 바둑판 → 게임 PC 조작 (중계를 안 거치는 직통, 12-17)
VU_FACK, VU_LAG = 6, 7      # FACK: 바둑판이 '이 번호 장까지 받음' · LAG: 게임 PC 가 '길이 밀려 장을 버리는 중' (바둑판 감도가 바로 내린다)
VU_LAG_CAP = 0.25           # 보낸 장이 평소보다 이만큼 넘게 못 받은 채 밀리면 더 쌓지 않고 버린다 → 풀리면 키 장부터 (12-17 밀림 한도)
VU_FEC, VU_FEC_G = 8, 10    # 여분 조각 (12-17): 한 장의 조각 10개마다 XOR 여분 1개 — 하나 잃으면 다시 달라 하지 않고 바로 메운다 (왕복 한 번 멈춤 없앰)
                            # 묶음은 엇갈리게(j % m) — 잇달아 m 개까지 잃어도 묶음마다 하나씩이라 다 메워진다. 옛 바둑판은 모르는 종류라 그냥 버린다


def vu_xor(bufs, ln):
    """같은 길이(ln)로 0 을 채운 조각들의 XOR."""
    x = 0
    for b in bufs:
        x ^= int.from_bytes(b.ljust(ln, b"\0"), "big")
    return x.to_bytes(ln, "big")


def vu_fec_make(chunks):
    """한 장의 조각들 → [(묶음 번호, 여분 내용)]. 여분 = 길이들의 XOR(2바이트) + 내용들의 XOR."""
    n = len(chunks)
    m = (n + VU_FEC_G - 1) // VU_FEC_G
    out = []
    for g in range(m):
        grp = chunks[g::m]
        ln, lx = max(len(c) for c in grp), 0
        for c in grp:
            lx ^= len(c)
        out.append((g, struct.pack("!H", lx) + vu_xor(grp, ln)))
    return out


def vu_fec_fix(n, got, par):
    """모인 조각(got: 번호→내용)과 여분(par: 묶음→내용)으로, 묶음마다 하나만 빠졌으면 메운다 → 메운 수."""
    m = (n + VU_FEC_G - 1) // VU_FEC_G
    fixed = 0
    for g, pb in list(par.items()):
        miss = [j for j in range(g, n, m) if j not in got]
        if len(miss) != 1:
            if not miss:
                par.pop(g, None)
            continue
        others = [got[j] for j in range(g, n, m) if j != miss[0]]
        lx = struct.unpack_from("!H", pb)[0]
        for c in others:
            lx ^= len(c)
        body = pb[2:]
        if lx > len(body):
            continue
        got[miss[0]] = vu_xor([body] + others, len(body))[:lx]
        par.pop(g, None)
        fixed += 1
    return fixed


# 화질 단계 (압축 양 배수, 최대 폭, 최대 장수) — 바둑판이 '밀린다'고 하면 내리고, 깨끗하면 한 칸씩 올린다 (12-15 약한 PC·약한 인터넷).
# 12-17 감도: 4단계(1.0→0.6 한 번에 뚝)를 9단계로 잘게 — 0~5 는 압축 양만 조금씩 (압축기 그대로, 키 장 없이 바로 바뀜) · 6~8 은 크기·장수까지.
VID_LV = [(1.0, 0, 60), (0.85, 0, 60), (0.72, 0, 60), (0.6, 0, 60), (0.5, 0, 60), (0.42, 0, 60),
          (0.4, 1920, 30), (0.32, 1920, 30), (0.25, 1600, 20)]
VID_LV_OLD = [0, 3, 6, 8]                                  # 옛 4단계 번호(lv) → 새 단계 — 옛 바둑판이 보낸 것
VID_ABR = False   # 바둑판 자동 화질 조절 — 12-23 끔: 단계 0↔1 을 몇 초마다 오가며 그때마다 게임 PC 가 압축 방식을 바꿔 멈춤·흐림·안 돌아옴 (사용자 '흐릿해지고 돌아오지도 않고'). SUNAI 처럼 늘 원래 화질·그래픽카드 60장
VID_LV_SMALL = 6                                           # 크기를 1920 으로 줄이는 첫 단계 (게임 PC 가 압축을 못 따라갈 때 스스로)


def lv_msg(d):
    """바둑판이 보낸 화질 단계 — 새 바둑판은 lv2(9단계), 옛 바둑판은 lv(4단계)."""
    try:
        if "lv2" in d:
            return max(0, min(len(VID_LV) - 1, int(d.get("lv2") or 0)))
        return VID_LV_OLD[max(0, min(3, int(d.get("lv") or 0)))]
    except Exception:
        return 0


def lv_old(lv):
    """새 단계 → 옛 4단계 (옛 게임 PC 에 보낼 때)."""
    return 0 if lv <= 0 else 1 if lv < 6 else 2 if lv < 8 else 3
VID_TS = b"MVts"                                           # 장 끝에 붙이는 '보낸 때' 표시 (바둑판이 길에서 밀린 시간을 잰다)


def h264_key(b):
    """H.264 한 장이 키 장(SPS·IDR 로 시작)인지 — 앞 400바이트만 본다."""
    i = b.find(b"\x00\x00\x01", 0, 400)
    while 0 <= i < 400 and i + 3 < len(b):
        t = b[i + 3] & 0x1F
        if t in (5, 7):
            return 1
        if t == 1:
            return 0
        i = b.find(b"\x00\x00\x01", i + 3, 400)
    return 0


class VUSend:
    """게임 PC 쪽: 한 장을 조각내 보내고, 최근 120장을 들고 있다가 다시 달라는 조각을 보낸다."""

    def __init__(self, ip, port, tok):
        import collections
        self.tok, self.lock = tok, threading.Lock()
        self.u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.u.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4 << 20)
        self.u.connect((ip, int(port)))
        self.port = self.u.getsockname()[1]
        self.ok = self.on = self.dead = self.idr = False
        self.seq, self.ring = 0, collections.OrderedDict()
        self.st = {"nack": 0, "re": 0, "idr": 0, "fec": 0}
        self.tsent, self.acked, self.fack, self.drop = {}, -1, False, False   # 밀림 한도: 보낸 때 · 받았다고 한 번호 · 답을 주는 바둑판인가 · 버리는 중
        self.base = [9.0, 9.0, 0.0]                        # 보내고 '받음'이 오기까지 평소 걸리는 시간 (최근 30~60초의 가장 짧은 것)
        threading.Thread(target=self._rx, daemon=True).start()
        threading.Thread(target=self._hello, daemon=True).start()

    def _pk(self, kind, seq=0, i=0, n=0, k=0, data=b""):
        return VU_H.pack(b"MV", self.tok, kind, seq, i, n, k) + data

    def _tx(self, b):
        try:
            self.u.send(b)
        except OSError:
            pass

    def _hello(self):
        t0 = time.time()
        while not self.ok and not self.dead and time.time() - t0 < 6:
            self._tx(self._pk(VU_HELLO))
            time.sleep(0.1)
        while self.ok and not self.dead:                   # 길이 열린 뒤엔 1초마다 — 바뀐 장만 보내는 PC 는 한참 조용할 수 있다
            time.sleep(1.0)
            self._tx(self._pk(VU_HELLO))

    def _rx(self):
        self.u.settimeout(1)
        try:                                               # 조작도 이 길로 온다 — 게임보다 먼저
            import ctypes
            ctypes.windll.kernel32.SetThreadPriority(ctypes.windll.kernel32.GetCurrentThread(), 2)
        except Exception:
            pass
        while not self.dead:
            try:
                b = self.u.recv(65536)
            except socket.timeout:
                continue
            except ConnectionResetError:                   # 아직 상대가 안 열렸을 때 오는 '닿지 않음' — 무시
                continue
            except OSError:
                break
            if len(b) < VU_H.size:
                continue
            mg, tk, kind, seq, i, n, k = VU_H.unpack_from(b)
            if mg != b"MV" or tk != self.tok:
                continue
            if kind == VU_HELLO:
                self._tx(self._pk(VU_ACK))
            elif kind == VU_ACK:
                self.ok = True
            elif kind == VU_NACK:
                self.st["nack"] += 1
                with self.lock:
                    fr = self.ring.get(seq)
                if fr:
                    m = (len(b) - VU_H.size) // 2
                    idx = struct.unpack_from("!%dH" % m, b, VU_H.size) if m else range(len(fr))
                    for j in idx:
                        if j < len(fr):
                            self._tx(fr[j])
                            self.st["re"] += 1
            elif kind == VU_IDR:
                self.idr = True
                self.st["idr"] += 1
            elif kind == VU_INP:
                inp_udp(b[VU_H.size:])
            elif kind == VU_FACK:
                now = time.time()
                with self.lock:
                    self.fack = True
                    t0 = self.tsent.get(seq)
                    if seq > self.acked:
                        self.acked = seq
                    if t0:
                        d = now - t0
                        bs = self.base
                        if now - bs[2] > 30:
                            bs[0], bs[1], bs[2] = bs[1], d, now
                        bs[1] = min(bs[1], d)

    def lag(self, now=None):
        """보내 놓고 아직 '받음'이 안 온 가장 옛 장이 평소보다 얼마나 밀렸나 (초). 답을 안 주는 옛 바둑판이면 0."""
        if not self.fack or self.acked >= self.seq - 1:
            return 0.0
        t0 = self.tsent.get(self.acked + 1)
        if not t0:
            return 0.0
        return max(0.0, (now or time.time()) - t0 - min(self.base[0], self.base[1], 1.0))

    def send(self, data, key, cap=True):
        """한 장 보내기. cap: 압축기가 바로 키 장을 만들 수 있는 길(PyAV)이면 밀림 한도를 쓴다 —
        길이 밀려 '받음'이 VU_LAG_CAP 넘게 늦으면 더 쌓지 않고 버리고(쌓으면 그만큼 늦게 보일 뿐), 풀리면 키 장부터 다시 보낸다."""
        if cap and self.fack:
            lg = self.lag()
            if not self.drop and lg > VU_LAG_CAP:
                self.drop = True
                self.st["lagn"] = self.st.get("lagn", 0) + 1
                self._tx(self._pk(VU_LAG, self.seq))         # 바둑판 감도가 바로 한 칸 내리게
            if self.drop:
                if lg > VU_LAG_CAP / 2 or not key:         # 아직 밀림 · 풀렸으면 키 장을 청하고 그때까지 버림
                    if lg <= VU_LAG_CAP / 2:
                        self.idr = True
                    self.st["skip"] = self.st.get("skip", 0) + 1
                    return
                self.drop = False
        elif self.drop:
            self.drop = False
        with self.lock:
            seq = self.seq
            self.seq += 1
            n = max(1, (len(data) + VU_CH - 1) // VU_CH)
            ch = [data[j * VU_CH:(j + 1) * VU_CH] for j in range(n)]
            pk = [self._pk(VU_DATA, seq, j, n, key, ch[j]) for j in range(n)]
            fec = [self._pk(VU_FEC, seq, g, n, key, b) for g, b in vu_fec_make(ch)]   # 조각 뒤에 보낸다 (먼저 온 조각으로 바로 메우게)
            self.st["fec"] += len(fec)
            self.ring[seq] = pk
            self.tsent[seq] = time.time()
            while len(self.ring) > 120:
                s0, _ = self.ring.popitem(last=False)
                self.tsent.pop(s0, None)
        for p in pk + fec:
            self._tx(p)

    def close(self):
        self.dead = True
        try:
            self.u.close()
        except Exception:
            pass


class VURecv:
    """바둑판 쪽: 조각을 모아 순서대로 한 장씩 out() 으로 넘긴다. 빠진 조각은 다시 달라고, 늦으면 버리고 키 장을 기다린다."""
    RTO, GIVEUP, KEYWAIT = 0.05, 0.35, 2.0

    def __init__(self, aip, tok, out):
        self.aip, self.tok, self.out = aip, tok, out
        self.u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.u.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8 << 20)
        self.u.connect((aip, 9))                           # 아직 상대 칸을 몰라 아무 데나 — 내 칸 번호·내 주소를 정하려고 (bind 안 함)
        self.ip, self.port = self.u.getsockname()[:2]
        self.lock = threading.Lock()
        self.fr, self.nt = {}, {}                          # 장 번호 → [조각 수, {번호: 조각}, 키 장, {묶음: 여분}] · 마지막으로 다시 달라고 한 때
        self.next, self.maxs, self.block, self.need_key = None, -1, None, 0.0
        self.got = self.dead = False
        self.last_rx, self.idr_t = 0.0, 0.0
        self.st = {"nack": 0, "lost": 0, "pk": 0, "lag": 0, "fec": 0}   # fec: 여분으로 메운 조각 수
        self.fack_s, self.fack_t = -1, 0.0                 # 마지막으로 '여기까지 받음'을 알린 번호 · 때

    def _pk(self, kind, seq=0, data=b""):
        return VU_H.pack(b"MV", self.tok, kind, seq, 0, 0, 0) + data

    def _tx(self, b):
        try:
            self.u.send(b)
        except OSError:
            pass

    def peer(self, aport):
        """게임 PC 의 UDP 칸 번호를 받음 — 그쪽으로 인사를 보내 길을 연다."""
        self.u.connect((self.aip, int(aport)))
        threading.Thread(target=self._rx, daemon=True).start()
        threading.Thread(target=self._hello, daemon=True).start()

    def _hello(self):
        t0 = time.time()
        while not self.got and not self.dead and time.time() - t0 < 6:
            self._tx(self._pk(VU_HELLO))
            time.sleep(0.1)

    def send_inp(self, body):
        """조작 하나를 게임 PC 로 직통 (같은 것이 중계로도 간다 — 먼저 닿은 것만 쓰인다)."""
        self._tx(self._pk(VU_INP, 0, body))

    def start_at(self, seq):
        """TCP 로 'UDP 시작' 표시가 옴 — 이 번호부터 UDP 로 온 장을 넘긴다 (그 앞 장들은 TCP 로 이미 넘어감)."""
        with self.lock:
            self.next = int(seq)
            for s in [s for s in self.fr if s < self.next]:
                self.fr.pop(s, None)

    def _rx(self):
        self.u.settimeout(0.01)
        while not self.dead:
            try:
                b = self.u.recv(65536)
            except socket.timeout:
                b = None
            except ConnectionResetError:
                b = None
            except OSError:
                break
            now = time.time()
            if b and len(b) >= VU_H.size:
                mg, tk, kind, seq, i, n, k = VU_H.unpack_from(b)
                if mg == b"MV" and tk == self.tok:
                    self.last_rx = now
                    if kind == VU_HELLO:
                        self.got = True
                        self._tx(self._pk(VU_ACK))
                    elif kind == VU_ACK:
                        self.got = True
                    elif kind == VU_LAG:                   # 게임 PC: 길이 밀려 장을 버리기 시작함
                        self.st["lag"] += 1
                    elif kind in (VU_DATA, VU_FEC) and n:
                        self.got = True
                        self.st["pk"] += 1
                        with self.lock:
                            if self.next is None or seq >= self.next:
                                f = self.fr.get(seq)
                                if f is None:
                                    f = self.fr[seq] = [n, {}, k, {}]
                                if len(f[1]) < f[0]:
                                    if kind == VU_DATA:
                                        f[1][i] = b[VU_H.size:]
                                    else:
                                        f[3][i] = b[VU_H.size:]
                                    if f[3] and len(f[1]) < f[0]:
                                        self.st["fec"] += vu_fec_fix(f[0], f[1], f[3])
                                self.maxs = max(self.maxs, seq)
            try:
                self._tend(now)
            except Exception as e:
                log("UDP 화면 받기 오류", repr(e)[:120])

    def _tend(self, now):
        outs = []
        with self.lock:
            if self.next is None:                          # 아직 TCP 로 받는 중 — 너무 쌓이면 옛 것 버림
                if len(self.fr) > 300:
                    for s in sorted(self.fr)[:100]:
                        self.fr.pop(s, None)
                return
            while True:
                f = self.fr.get(self.next)
                if f and len(f[1]) == f[0]:                # 다 모인 장 — 넘긴다
                    self.fr.pop(self.next)
                    self.nt.pop(self.next, None)
                    if self.need_key and not f[2] and now - self.need_key < self.KEYWAIT:
                        pass                               # 장을 버린 뒤 키 장 전까지는 안 넘긴다 (깨진 그림 대신 잠깐 멈춤)
                    else:
                        self.need_key = 0.0
                        outs.append(b"".join(f[1][j] for j in range(f[0])))
                    self.next += 1
                    self.block = None
                    continue
                if self.maxs <= self.next and not f:
                    break
                if not self.block or self.block[0] != self.next:
                    self.block = (self.next, now)
                if now - self.block[1] > self.GIVEUP:      # 너무 늦음 — 이 장은 버리고 새 키 장을 달라고
                    self.fr.pop(self.next, None)
                    self.nt.pop(self.next, None)
                    self.st["lost"] += 1
                    self.next += 1
                    self.block = None
                    if not self.need_key:
                        self.need_key = now
                    if now - self.idr_t > 0.5:
                        self.idr_t = now
                        self._tx(self._pk(VU_IDR))
                    continue
                break
            for s in range(self.next, min(self.maxs, self.next + 64) + 1):   # 빠진 조각 다시 달라기
                f = self.fr.get(s)
                if f and len(f[1]) == f[0]:
                    continue
                if s == self.maxs and f and now - self.last_rx < 0.02:   # 맨 끝 장은 아직 오는 중일 수 있다
                    continue
                if now - self.nt.get(s, 0) < self.RTO:
                    continue
                self.nt[s] = now
                miss = [j for j in range(f[0]) if j not in f[1]][:500] if f else []
                self._tx(self._pk(VU_NACK, s, struct.pack("!%dH" % len(miss), *miss)))
                self.st["nack"] += 1
            for s in [s for s in self.nt if s < self.next]:
                self.nt.pop(s, None)
            done_ = self.next - 1                          # 이 번호까지는 넘겼거나 버림 — 게임 PC 의 밀림 한도가 쓴다
            if done_ > self.fack_s or (done_ >= 0 and now - self.fack_t > 0.2):   # 새로 받았으면 바로, 아니면 0.2초마다 (답이 빠져도 되게)
                self.fack_s, self.fack_t = done_, now
                self._tx(self._pk(VU_FACK, done_))
        for b in outs:
            self.out(b)

    def close(self):
        self.dead = True
        try:
            self.u.close()
        except Exception:
            pass


VID_PUB = {"p": None}       # 지금 '보는 중'(빠르게)으로 찍고 압축하는 연결 — 같은 PC 를 또 보는 바둑판은 여기서 한 벌을 나눠 받는다 (12-16)


def vid_share_eff(pub):
    """나눠 주는 연결의 실제 속도·화질 단계 = 보는 곳들 중 가장 빠른 속도 · 가장 낮춘 단계 (회선이 제일 나쁜 곳에 맞춤)."""
    c = pub["ctl"]
    with pub["lk"]:
        subs = list(pub["subs"])
    rs = [x["rate"] for x in subs] + ([] if pub["gone"] else [c["rate_own"]])
    ls = [x["lv"] for x in subs] + ([] if pub["gone"] else [c["lv_own"]])
    c["rate"], c["lv"] = max(rs or [1]), max(ls or [0])
    c["ev"].set()


def vid_share_key(pub, sb):
    """나눠 받는 곳이 새 키 장을 원함 — 그 곳은 키 장까지 건너뛰고, 키 장 요청은 2초에 한 번만
    (그래픽카드 직접 압축은 키 장을 만들려면 다시 켜야 해서, 느린 곳이 처음 보던 화면까지 자꾸 끊기게 하지 않게)."""
    sb["need"] = True
    now = time.time()
    if now - sb.get("kt", 0.0) >= 2.0:
        sb["kt"] = now
        pub["ctl"]["key"] = True
        pub["ctl"]["ev"].set()


def vid_share_push(pub, kind, data):
    """찍고 압축한 장(또는 압축기 정보·5초 속도)을 나눠 받는 바둑판들 줄에. 밀린 곳은 버리고 새 키 장부터."""
    if not pub or not pub["subs"]:
        return
    key = kind == "v" and h264_key(data)
    with pub["lk"]:
        subs = list(pub["subs"])
    for sb in subs:
        if kind == "v" and sb["need"] and not key:
            continue
        try:
            sb["q"].put_nowait((kind, data))
            if key:
                sb["need"] = False
        except Exception:                                  # 그 바둑판이 못 따라옴 — 새 키 장부터
            if kind == "v":
                vid_share_key(pub, sb)


def vid_sub(cfg, req):
    """같은 PC 를 이미 다른 바둑판이 보고 있으면 — 새로 찍고 압축하지 않고 그 한 벌을 같이 보낸다.
    (예전엔 보는 곳마다 따로 찍고 압축해 게임 PC CPU 가 90% 넘게 차고, 먼저 보던 쪽은 1초 1장으로 떨어졌다 — 12-16 회사+집 no4.)
    나눠 받았으면 True (끝날 때까지 여기서), 나눠 줄 게 없으면 False (원래대로 새로 찍는다)."""
    import queue
    pub = VID_PUB["p"]
    if not pub or pub["end"] or pub["ctl"]["rate"] < 30:
        return False
    fps = max(10, min(60, int(req.get("fps") or 60)))
    sb = {"q": queue.Queue(maxsize=30), "need": True, "rate": max(1, min(fps, int(req.get("rate") or fps))), "lv": 0}
    s, dead, vu, slk, ab = None, [False], [None], threading.Lock(), [False]

    def tsend(t, body):
        with slk:
            send_msg(s, t, body)

    def vu_start(u):
        try:
            v = VUSend(str(u["ip"]), int(u["port"]), bytes.fromhex(str(u["tok"]))[:8])
            vu[0] = v
            tsend(T_VINFO, json.dumps({"udp": {"port": v.port}}).encode("utf-8"))
            t0 = time.time()
            while not v.ok and not dead[0] and time.time() - t0 < 6:
                time.sleep(0.05)
            log("UDP 화면 길 (나눠 받기)", "열림" if v.ok else "안 열림 — TCP 그대로", u.get("ip"))
        except Exception as e:
            log("UDP 화면 시작 실패", repr(e)[:120])

    def want_key():
        vid_share_key(pub, sb)

    def ctl_rd():
        try:
            while not dead[0]:
                try:
                    typ, body = recv_msg(s)
                except socket.timeout:
                    continue
                if typ == T_VID:
                    d = json.loads(body.decode("utf-8"))
                    sb["rate"] = max(1, min(fps, int(d.get("fps") or fps)))
                    if d.get("ab"):
                        ab[0] = True
                    if "lv" in d or "lv2" in d:
                        sb["lv"] = lv_msg(d)
                    if d.get("key"):
                        want_key()
                    vid_share_eff(pub)
                    if isinstance(d.get("udp"), dict) and not vu[0]:
                        threading.Thread(target=vu_start, args=(d["udp"],), daemon=True).start()
                    if d.get("udp_off") and vu[0]:
                        vu[0].ok = vu[0].on = False
                        want_key()
                        log("UDP 화면 끊김 — TCP 로 (나눠 받기)", vu[0].st)
        except Exception:
            pass
        dead[0] = True
    try:
        s = socket.create_connection((cfg["hub"], cfg["port"]), timeout=10)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 256 * 1024)
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        send_msg(s, T_HELLO, json.dumps({"role": "vsrc", "token": cfg["token"], "sid": req.get("sid")}).encode("utf-8"))
        s.settimeout(15)
        with pub["lk"]:
            if pub["end"]:
                return True                                # 그새 끝남 — 바둑판이 잠시 뒤 다시 연다
            pub["subs"].append(sb)
        threading.Thread(target=ctl_rd, daemon=True).start()
        want_key()
        vid_share_eff(pub)
        log("TCP 화면 나눠 받기 — 이미 찍고 있는 한 벌을 같이 보냄 (보는 곳 %d)" % (len(pub["subs"]) + (0 if pub["gone"] else 1)))
        if pub.get("info"):
            tsend(T_VINFO, json.dumps(dict(pub["info"], 나눔=1)).encode("utf-8"))
        while not dead[0]:
            try:
                it = sb["q"].get(timeout=1)
            except queue.Empty:
                if pub["end"]:
                    break
                continue
            if it is None:
                break
            kind, data = it
            if kind != "v":
                tsend(T_VINFO, json.dumps({kind: data} if kind == "stat" else dict(data, 나눔=1)).encode("utf-8"))
                continue
            if ab[0]:
                data = data + struct.pack(">Q", int(time.time() * 1000)) + VID_TS
            v = vu[0]
            if v and v.ok:
                if not v.on:
                    v.on = True
                    tsend(T_VINFO, json.dumps({"udp_on": v.seq}).encode("utf-8"))
                v.send(data, h264_key(data))
                if v.idr:                                  # 바둑판이 UDP 조각을 잃음 — 새 키 장부터
                    v.idr = False
                    want_key()
            else:
                tsend(T_VID, data)
    except Exception as e:
        if not isinstance(e, (OSError, ConnectionError)):
            log("TCP 화면 나눠 받기 오류", repr(e)[:160])
    finally:
        dead[0] = True
        with pub["lk"]:
            if sb in pub["subs"]:
                pub["subs"].remove(sb)
            last = pub["gone"] and not pub["subs"]
        if last:                                           # 처음 보던 바둑판은 이미 떠났고 나도 끝 — 찍기·압축도 끝낸다
            pub["dead"][0] = True
            pub["ctl"]["ev"].set()
        else:
            vid_share_eff(pub)
        try:
            if vu[0]:
                vu[0].close()
        except Exception:
            pass
        try:
            if s:
                s.close()
        except Exception:
            pass
        log("TCP 화면 나눠 받기 끝")
    return True


def vid_send(cfg, req):
    """TCP 화면 (리모트티 방식). 보는 중(60장)은 ffmpeg 로 그래픽카드 안에서 찍고 압축 (CPU 거의 안 씀),
    미리 받기(4장)나 ffmpeg 가 없을 때는 PyAV 로 (찍은 장을 CPU 로 꺼내 압축). 둘 사이를 오갈 때 끊김 없이 넘긴다 —
    새 쪽의 첫 키 장이 나올 때까지 옛 쪽이 계속 보낸다. 회선이 느리면 최신 장만 남기고 버린다."""
    import ctypes, queue, fractions
    k32 = ctypes.windll.kernel32
    k32.GetCurrentThread.restype = ctypes.c_void_p      # 64비트 손잡이 그대로 넘기게
    k32.SetThreadPriority.argtypes = [ctypes.c_void_p, ctypes.c_int]
    if int(req.get("rate") or req.get("fps") or 60) >= 30 and vid_sub(cfg, req):   # 이미 같은 화면을 찍는 중 — 한 벌 나눠 받음
        return
    if VID_LIVE[0] >= 2:                                   # 한 PC 에 동시에 둘까지 (그래픽카드 압축기 수 제한)
        return
    has_av = av_quick() or (not ff_path() and ensure_av())   # ffmpeg 가 있으면 PyAV 는 없어도 된다 (깔기를 기다리지 않음)
    way = str(req.get("way") or "auto")                    # 시험용: pyav · dda · ddadl · gfx 하나만 쓰게 (auto = 평소)
    VID_NOPRIO[0] = req.get("prio") == 0
    if way in ("pyav", "pyx") and not has_av or way in FF_SRC and not ff_path():
        return
    if not has_av and not ff_path():
        return
    VID_LIVE[0] += 1
    if VID_LIVE[0] == 1:
        vid_prio(True)
    s, dead = None, [False]
    tm = [time.time()]
    try:
        s = socket.create_connection((cfg["hub"], cfg["port"]), timeout=10)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 256 * 1024)
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        send_msg(s, T_HELLO, json.dumps({"role": "vsrc", "token": cfg["token"], "sid": req.get("sid")}).encode("utf-8"))
        s.settimeout(15)
        fps = max(10, min(60, int(req.get("fps") or 60)))
        kbps = max(2000, min(60000, int(req.get("kbps") or 15000)))
        mw = int(req.get("w") or 0)                        # 바둑판이 고른 1:1 화면 폭 (0 = 원래) — CPU 압축일 때만 줄인다
        ctl = {"rate": max(1, min(fps, int(req.get("rate") or fps))), "ev": threading.Event(), "lv": 0, "ab": False, "key": False, "lv_me": 0}
        ctl["rate_own"], ctl["lv_own"] = ctl["rate"], 0    # 내 바둑판이 원하는 것 (나눠 받는 곳이 있으면 ctl 은 그중 큰 값)
        pub = {"ctl": ctl, "subs": [], "lk": threading.Lock(), "info": None, "gone": False, "end": False, "dead": dead}

        def pub_take():
            """보는 중(빠르게)이 되면 이 연결이 나눠 주는 쪽 — 지금 나눠 주는 게 없거나 느리게(미리 받기)일 때만."""
            p_ = VID_PUB["p"]
            if ctl["rate"] >= 30 and p_ is not pub and (not p_ or p_["end"] or (p_["ctl"]["rate"] < 30 and not p_["subs"])):
                VID_PUB["p"] = pub
        pub_take()
        spec = [None]                                      # 지금 압축기 (이름, 옵션, CPU 압축?, 원래 폭, 원래 높이) — 단계가 바뀌면 같은 걸 다른 크기로 다시 만든다
        VID_CTLS.append(ctl)
        vid_one_high(ctl)
        slk, vu = threading.Lock(), [None]                 # TCP 보내기 잠금 (조절 일꾼도 보낸다) · UDP 화면

        def tsend(t, body):
            if pub["gone"]:                                # 내 바둑판은 떠났고 나눠 받는 곳만 남음
                return
            with slk:
                send_msg(s, t, body)

        def vu_start(u):
            try:
                v = VUSend(str(u["ip"]), int(u["port"]), bytes.fromhex(str(u["tok"]))[:8])
                vu[0] = v
                tsend(T_VINFO, json.dumps({"udp": {"port": v.port}}).encode("utf-8"))
                t0 = time.time()
                while not v.ok and not dead[0] and time.time() - t0 < 6:
                    time.sleep(0.05)
                log("UDP 화면 길", "열림" if v.ok else "안 열림 — TCP 그대로", u.get("ip"))
            except Exception as e:
                log("UDP 화면 시작 실패", repr(e)[:120])

        def vsend(data, kf=True):
            """한 장 보내기 — UDP 길이 열렸으면 UDP 로 (처음 넘어갈 때 TCP 로 '여기부터 UDP' 표시), 아니면 TCP.
            kf: 이 압축기가 청하면 바로 키 장을 만드는가 (그래픽카드 직접 압축은 다시 켜야 해서 밀림 한도를 안 쓴다)."""
            vid_share_push(pub, "v", data)                 # 같은 화면을 보는 다른 바둑판들에도 이 한 벌을
            if pub["gone"]:
                return
            if ctl["ab"]:                                  # 새 바둑판 — 장 끝에 보낸 때(ms)를 붙인다 (옛 바둑판엔 안 붙임)
                data = data + struct.pack(">Q", int(time.time() * 1000)) + VID_TS
            v = vu[0]
            if v and v.ok:
                if not v.on:
                    v.on = True
                    tsend(T_VINFO, json.dumps({"udp_on": v.seq}).encode("utf-8"))
                v.send(data, h264_key(data), kf)
            else:
                tsend(T_VID, data)

        def want_key():
            """바둑판이 장을 버려 새 키 장이 필요함."""
            if ctl["key"]:                                 # 바둑판이 밀린 장을 버렸다 — 새 키 장부터
                ctl["key"] = False
                return True
            v = vu[0]
            if v and v.idr:
                v.idr = False
                return True
            return False

        def ctl_rd():                                      # 바둑판이 보내는 "지금 보는 중(60장) / 미리 받기(4장)"
            try:
                while not dead[0]:
                    try:
                        typ, body = recv_msg(s)
                    except socket.timeout:
                        continue
                    if typ == T_VID:
                        d = json.loads(body.decode("utf-8"))
                        r_ = max(1, min(fps, int(d.get("fps") or fps)))
                        p_ = VID_PUB["p"]
                        if r_ >= 30 > ctl["rate_own"] and p_ and p_ is not pub and not p_["end"] and p_["ctl"]["rate"] >= 30:
                            log("다른 바둑판이 이 PC 를 보는 중 — 이 연결은 끝내고 그 한 벌을 나눠 받게 한다")
                            break                          # 바둑판이 곧 다시 열면 vid_sub 로 붙는다 (예전엔 서로 1초 1장으로 밀어냈다)
                        ctl["rate_own"] = r_
                        if d.get("ab"):
                            ctl["ab"] = True
                        if ("lv" in d or "lv2" in d) and VID_ABR:   # 12-23 자동 화질 조절 끔 — 옛 바둑판이 단계를 보내도 따르지 않는다
                            lv_ = lv_msg(d)
                            if lv_ != ctl["lv_own"]:
                                log("화질 단계", ctl["lv_own"], "→", lv_, "(바둑판이 밀린다고 함)" if lv_ > ctl["lv_own"] else "(여유 생김)")
                                ctl["lv_own"] = lv_
                        if d.get("key"):
                            ctl["key"] = True
                        vid_share_eff(pub)
                        pub_take()
                        vid_one_high(ctl)
                        if isinstance(d.get("udp"), dict) and not vu[0]:   # 바둑판이 UDP 로 받겠다 — 길을 연다
                            threading.Thread(target=vu_start, args=(d["udp"],), daemon=True).start()
                        if d.get("udp_off") and vu[0]:     # 바둑판에 UDP 가 안 옴 — TCP 로 돌아가고 새 키 장
                            vu[0].ok = vu[0].on = False
                            vu[0].idr = True
                            log("UDP 화면 끊김 — TCP 로", vu[0].st)
            except Exception:
                pass
            with pub["lk"]:
                pub["gone"] = True
                keep = bool(pub["subs"]) and not dead[0]
            if keep:                                       # 내 바둑판은 떠났지만 같은 화면을 나눠 받는 곳이 남음 — 찍기·압축은 계속
                log("처음 보던 바둑판이 떠남 — 나눠 받는 곳 %d 를 위해 계속 찍는다" % len(pub["subs"]))
                vid_share_eff(pub)
                return
            dead[0] = True                                 # 바둑판이 끊음 — 보내는 쪽도 끝낸다 (예전엔 몰라서, 그림을 안 보내며 기다리던 미리 받기(no3 처럼 PyAV 없는 PC)가
            ctl["ev"].set()                                # 끝나지 않고 '동시에 둘' 자리를 차지 → 그 뒤로 그 PC 를 열어도 TCP 화면이 안 옴 (12-13 no3 실측)
        threading.Thread(target=ctl_rd, daemon=True).start()
        sk = {"t": time.time(), "cap": 0, "enc": 0, "enc_s": 0.0, "send_s": 0.0}   # 5초마다 게임 PC 쪽 속도를 바둑판에 (렉 원인 가리기)
        cpu_ = {"t": 0.0, "v": 0, "me": 0, "pk": 0, "a": None}

        def cpu_now():
            """이 PC 전체 CPU % · 문뷰 몫 % (1초마다 다시 잰다) — 절전 풀 때 게임이 CPU 를 다 쓰면 문뷰가 물러나게 (12-14 no17)."""
            if time.time() - cpu_["t"] < 1.0:
                return cpu_["v"]
            FT = ctypes.c_ulonglong
            i, kk, uu, c_, e_, pk_, pu_ = FT(), FT(), FT(), FT(), FT(), FT(), FT()
            k32.GetSystemTimes(ctypes.byref(i), ctypes.byref(kk), ctypes.byref(uu))
            k32.GetCurrentProcess.restype = ctypes.c_void_p
            k32.GetProcessTimes(ctypes.c_void_p(k32.GetCurrentProcess()), ctypes.byref(c_), ctypes.byref(e_), ctypes.byref(pk_), ctypes.byref(pu_))
            b = (i.value, kk.value + uu.value, pk_.value + pu_.value)
            a = cpu_["a"]
            if a and b[1] > a[1]:
                tot = b[1] - a[1]
                cpu_["v"] = round(100 * (1 - (b[0] - a[0]) / tot))
                cpu_["me"] = round(100 * (b[2] - a[2]) / tot)
                cpu_["pk"] = max(cpu_["pk"], cpu_["v"])
            cpu_.update(a=b, t=time.time())
            return cpu_["v"]

        def tick(n_cap, enc_s, send_s, way):
            sk["cap"] += n_cap
            sk["enc"] += 1
            sk["enc_s"] += enc_s
            sk["send_s"] += send_s
            if time.time() - sk["t"] >= 5:
                dt = time.time() - sk["t"]
                st5 = {"찍기장": round(sk["cap"] / dt), "압축장": round(sk["enc"] / dt),
                       "압축ms": round(sk["enc_s"] / max(1, sk["enc"]) * 1000, 1),
                       "보내기ms": round(sk["send_s"] / max(1, sk["enc"]) * 1000, 1), "속도": ctl["rate"], "방식": way,
                       "CPU": cpu_now(), "CPU최고": cpu_["pk"], "문뷰CPU": cpu_["me"]}
                cpu_["pk"] = 0
                if vu[0] and vu[0].on:
                    st5["UDP"] = dict(vu[0].st)
                if INLAG["n"]:                             # 조작이 이 PC 에서 밀렸나 — 늦음 = 가장 빨리 온 조작보다 얼마나 늦게 처리됐나
                    st5["조작"] = {"수": INLAG["n"], "늦음최대ms": round(INLAG["max"]), "건너뜀": INLAG["drop"],
                                  "처리최대ms": round(INLAG["slow"], 1), "직통먼저": INLAG.get("udp", 0), "중계먼저": INLAG.get("tcp", 0),
                                  "순서기다림": INLAG.get("hold", 0)}
                    INLAG.update(n=0, max=0.0, drop=0, slow=0.0, udp=0, tcp=0, hold=0)
                tsend(T_VINFO, json.dumps({"stat": st5}).encode("utf-8"))
                vid_share_push(pub, "stat", st5)
                sk.update(t=time.time(), cap=0, enc=0, enc_s=0.0, send_s=0.0)

        def info(name, w, h):
            tm.append(time.time())
            d = {"enc": name, "w": w, "h": h, "kbps": kbps, "fps": fps,
                 "걸린초": round(tm[-1] - tm[0], 2)}
            tsend(T_VINFO, json.dumps(d).encode("utf-8"))
            pub["info"] = d
            vid_share_push(pub, "info", d)
            log("TCP 화면 보냄", d)

        def ff_pump(f):
            """그래픽카드 직접 압축 쪽을 보낸다 — 미리 받기로 내려가거나 ffmpeg 가 멈추면 돌아온다."""
            info(f.enc + " (그래픽카드 직접%s)" % (("" if f.src != "dda0" else " · 바뀐 장만") if way == "auto" else " " + way), 0, 0)
            lim = 0 if f.src == "dda0" else 25             # 바뀐 장만 보내면 안 움직이는 화면(절전 등)은 장수가 0 에 가깝다 — 느린 것과 구별이 안 돼 CPU 압축으로 넘기지 않는다
            w5 = {"t": time.time(), "n": 0, "low": 0, "rs": time.time()}
            while not dead[0]:
                if way == "auto" and time.time() - w5["t"] >= 5:   # 보는 중인데 1초 25장도 안 나옴 (두 번 연속) — 그래픽 메모리가 꽉 찬 바쁜 PC
                    per = w5["n"] / (time.time() - w5["t"])
                    w5["low"] = w5["low"] + 1 if ctl["rate"] >= 30 and per < lim else 0
                    w5.update(t=time.time(), n=0)
                    if w5["low"] >= 2:                     # 12-13 no9 실측: 그래픽카드 압축 10.6장·멈춤 있음 ↔ CPU 압축 22~32장·멈춤 0
                        PYX_UNTIL[0] = time.time() + 3600
                        try:
                            with open(os.path.join(HERE, "moonview_pyx.txt"), "w") as fp:
                                fp.write(str(PYX_UNTIL[0]))
                        except Exception:
                            pass
                        log("그래픽카드 압축이 1초 %.0f장뿐 — 1시간 동안 CPU 압축(리모트티 방식)으로" % per)
                        return
                if time.time() - w5.get("rs", 0) > 3 and want_key():   # 바둑판이 장을 버림·UDP 로 잃음 — ffmpeg 는 도중에 키 장을 못 만들어 다시 켠다 (그동안 가벼운 방식이 잇는다). 켠 지 3초 안의 요청은 버리지 않고 3초 뒤 처리 (12-23 버렸더니 키 장이 60초 뒤라 화면 멈춤)
                    log("키 장 다시 — 그래픽카드 압축 다시 시작")
                    return
                if ctl["rate"] < 30 and way == "auto":     # 미리 받기로 내려감 — ffmpeg(그래픽 메모리 250~350MB)를 끄고 가벼운 방식으로
                    return
                if ctl["lv"] >= 1 and way == "auto":       # 바둑판이 밀린다고 함 — 압축 양·크기를 바로 바꿀 수 있는 쪽(PyAV)으로
                    log("화질 단계 %d — 그래픽카드 직접 압축에서 조절되는 압축으로" % ctl["lv"])
                    return
                try:
                    it = f.q.get(timeout=3)
                except queue.Empty:
                    if time.time() - sk["t"] >= 5:         # 바뀐 장만 보내면 절전 화면처럼 안 움직일 때 한참 보낼 게 없다 — 5초마다 알려 바둑판이 30초 기다리다 끊지 않게
                        tick(0, 0.0, 0.0, "직접" if f.src != "dda0" else "직접·바뀐 장만")
                    continue
                if it is None:                             # 멈춤 (잠금 화면·해상도 바뀜 등) — 다시 시작해 본다
                    log("그래픽카드 직접 압축 멈춤", " / ".join(f.err))
                    time.sleep(0.5)
                    return
                t2 = time.perf_counter()
                vsend(it[1], False)
                w5["n"] += 1
                tick(1, 0.0, time.perf_counter() - t2, "직접" if f.src != "dda0" else "직접·바뀐 장만")

        def dda_close(i):
            try:
                i.close()
            except Exception:
                pass
            VID_DDA[0] -= 1

        def other_fast():
            """이 PC 를 다른 연결이 빠르게(보는 중) 보고 있나 — 화면 찍기(ddagrab)는 한 번에 하나만 열린다."""
            return any(c is not ctl and c["rate"] >= 30 for c in VID_CTLS)

        def pyx_now():
            return way == "pyx" or (way == "auto" and (time.time() < PYX_UNTIL[0] or vram_full()))   # 12-23 밤: 2.27 의 '늘 그래픽카드 60장'은 장당 데이터 0.66→0.20Mb 로 흐려지고 0.2초 멈춤이 늘어(분당 0→11) 되돌림 — 그래픽 메모리 92%↑면 CPU 압축(30장·선명)

        def ff_can():
            return way == "auto" and not pyx_now() and ff_path() and any(time.time() - FF["bad"].get(ff_key(e), 0) >= 300 and ff_key(e) not in ff_never() for e in FF_OPTS)

        def lite_run():
            """미리 받기 — 그래픽 메모리를 전혀 안 쓰는 가벼운 방식: 윈도우 기본 찍기(GDI) + CPU 압축(x264), 1초에 1장.
            (12-12 no2 실측: 예전 미리 받기는 그 PC 그래픽 메모리를 494MB 잡아 넘침을 450→690MB 로 키웠다 — 옆 PC 게임까지 버벅임)
            보는 중으로 올라가면 그래픽카드 직접 압축을 뒤에서 준비하는 동안 이걸로 빠르게 이어 보내고, 준비되면 그걸 돌려준다."""
            try:
                ctypes.windll.user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))   # 화면 배율과 상관없이 진짜 픽셀
            except Exception:
                pass
            st = {"fstart": None, "pstart": None, "ret": None}
            try:
                st["ret"] = lite_loop(st)
                return st["ret"]
            finally:
                th = st["fstart"]
                if th and (th.is_alive() or st["res"].get("f") not in (None, st["ret"])):   # 켜지는 중이거나, 다 켜졌는데 안 쓰고 끝남
                    ff_reap(th, st["res"])
                pt = st["pstart"]                          # 미리 열던 PyAV 찍기도 — 넘겨주지 않았으면 닫는다
                if pt and not (isinstance(st["ret"], tuple)):
                    def close_p(pt=pt):
                        pt.join()
                        pp = pt.pres.get("p")
                        if pp:
                            dda_close(pp[0])
                    threading.Thread(target=close_p, daemon=True).start()

        def lite_loop(st):
            import av
            from PIL import ImageGrab
            enc, pts, fstart, res, pstart = None, 0, None, {}, None
            gdi = way == "gdi"                             # 그래픽카드를 안 쓰는 보기: 윈도우 기본 찍기 + 줄이기 + CPU 압축 (그래픽 메모리 넘치는 PC 용, 12-13 no9·no17)
            while not dead[0]:
                t1 = time.time()
                if pstart and ctl["rate"] < 30 and not pstart.is_alive():   # 미리 열던 PyAV 를 안 쓰게 됨 — 그래픽 메모리 놓기
                    pp = pstart.pres.get("p")
                    if pp:
                        dda_close(pp[0])
                    pstart = st["pstart"] = None
                if ctl["rate"] >= 30 and not gdi:
                    if not ff_can() or ctl["lv"] >= 1 or ctl["lv_me"] >= 1:   # 그래픽카드 직접이 안 되는 PC · 바둑판이 화질을 낮춤(그래픽카드 직접은 압축 양을 못 바꿈) — PyAV 를 뒤에서 열고, 열리면 넘긴다. 12-23 2.27 에서 낮춘 단계를 안 봐서 그래픽카드 직접 ↔ 가벼운 방식을 0.4초마다 오감(no16 10장/초·클릭 늦음)
                        if not pstart:
                            pres = {}
                            pstart = threading.Thread(target=lambda: pres.update(p=pyav_open()), daemon=True)
                            pstart.pres = pres
                            pstart.start()
                            st["pstart"] = pstart
                        elif not pstart.is_alive():
                            return ("pyav", pstart.pres.get("p"))
                    elif not fstart:
                        fstart = threading.Thread(target=lambda r=res: r.update(f=ff_start(fps, kbps, ff_src(), wait=10)), daemon=True)   # 바쁜 PC 는 첫 장까지 몇 초
                        fstart.start()
                        st.update(fstart=fstart, res=res)
                    elif not fstart.is_alive():
                        f = res.get("f")
                        if f and ctl["rate"] >= 30:
                            return f
                        if f:
                            f.kill()
                        if not f:
                            return "pyav"
                        fstart, res = None, {}
                        st["fstart"] = None
                input_desk()
                im = grab_scaled(GDI_W) if gdi else ImageGrab.grab()
                if not enc:
                    enc = av.CodecContext.create("libx264", "w")
                    enc.width, enc.height, enc.pix_fmt = im.width // 2 * 2, im.height // 2 * 2, "yuv420p"
                    enc.time_base, enc.framerate = fractions.Fraction(1, fps), fps
                    enc.gop_size, enc.max_b_frames = fps * 600, 0
                    enc.colorspace = enc.color_primaries = enc.color_trc = enc.color_range = 1   # BT.709·보통 밝기 범위 꼬리표 — 받는 쪽 모든 그리기 길이 같은 색으로 (12-14)
                    enc.options = {"preset": "veryfast", "tune": "zerolatency", "crf": "20", "threads": "4" if gdi else "2"}   # ultrafast 는 네모 경계 다듬기(디블록)를 꺼서 열 때 잠깐 네모가 보였다 — 1장 5→9ms 라 그대로 가벼움 (12-13)
                    enc.open()
                    info("x264 (그래픽카드 안 씀)" if gdi else "x264 (가벼운 미리 받기)", enc.width, enc.height)
                fr = av.VideoFrame.from_image(im).reformat(width=enc.width, height=enc.height, format="yuv420p", dst_colorspace="ITU709", dst_color_range="MPEG")
                if want_key():
                    try:
                        fr.pict_type = av.video.frame.PictureType.I
                    except Exception:
                        pass
                fr.pts = pts
                pts += 1
                t2 = time.perf_counter()
                pks = enc.encode(fr)
                t3 = time.perf_counter()
                for pk in pks:
                    vsend(bytes(pk))
                tick(1, t3 - t2, time.perf_counter() - t3, "GDI" if gdi else "가벼움")
                if ctl["rate"] < 30:                       # 1초에 1장 (보기로 바뀌면 바로 깸)
                    ctl["ev"].clear()
                    ctl["ev"].wait(max(0.0, 1.0 - (time.time() - t1)))
                elif gdi:
                    ctl["ev"].clear()
                    ctl["ev"].wait(max(0.0, 1.0 / ctl["rate"] - (time.time() - t1)))
            return None

        def mk_enc(name, opts, pyx, w0, h0, lv):
            """압축기 하나 만들기 — 화질 단계(lv)에 맞는 크기·압축 양으로."""
            import av
            k_, mw_, _ = VID_LV[lv]
            fmts = [x.name for x in av.Codec(name, "w").video_formats or []]
            fmt = "yuv420p" if pyx else ("bgra" if "bgra" in fmts else ("nv12" if "nv12" in fmts else "yuv420p"))
            e = av.CodecContext.create(name, "w")
            w, h = w0, h0
            if mw_ and w0 > mw_:                           # 밀리는 단계 — 줄여서 보낸다 (받는 PC 가 풀기도 가벼워짐)
                w, h = mw_, int(h0 * mw_ / w0)
            # 크기는 원래대로가 기본 (2560) — 1920 으로 줄였더니 리모트티보다 흐렸다 (12-13 사용자 '화질도 훨씬 좋고')
            e.width, e.height = w // 2 * 2, h // 2 * 2
            fps_ = min(fps, 30) if name == "libx264" else fps   # CPU 압축은 1초 30장까지만 보낸다 — 60장이라 적으면 x264 가 장마다 양을 반만 써서 화질이 절반(실측 8.6Mb/s, 12-22 '흐릿')
            e.pix_fmt, e.time_base, e.framerate = fmt, fractions.Fraction(1, fps_), fps_
            kb = int((kbps * 1.3 if pyx else kbps) * k_)   # ultrafast 는 같은 속도에서 조금 거칠어 — 회선은 여유 있어 양을 늘려 메운다
            e.bit_rate, e.gop_size, e.max_b_frames = kb * 1000, fps * 60, 0
            if fmt == "yuv420p":                           # BT.709 로 바꿔 넣으니 꼬리표도 — 없으면 큰 창 닫을 때 칸에 남기는 그림·GDI 그리기가 BT.601 로 풀어 색이 틀어진다 (12-14)
                e.colorspace = e.color_primaries = e.color_trc = e.color_range = 1
            e.options = dict(opts, maxrate=str(kb * 1000), bufsize=str(kb * 500))
            e.open()
            return e, fmt

        def pyav_open(cpu=False):
            """PyAV 찍기·압축기 열기 (AMF 는 여는 데 0.3~0.6초) — 가벼운 방식이 그림을 보내는 동안 뒤에서 미리 연다.
            cpu=True: 미리 받기용 — 그래픽카드 압축기 대신 CPU 압축(x264). 찍기+CPU 압축은 그래픽 메모리 11MB 뿐 (12-15 실측)"""
            import av
            inp = None
            cpu = pyx_now() or cpu                         # 그래픽 메모리 첫 재기(0.5초)를 미리 받기 때 해 둔다 — 넘기는 순간에 재면 0.5초 멈춤
            dx_release()                                   # 칸 그림 DXGI 를 먼저 내려놓는다 (한 프로그램에 하나뿐, 12-21)
            input_desk()
            try:
                for i in range(8):                         # 방금 닫은 찍기가 아직 안 풀렸으면 잠깐 기다렸다 다시
                    try:
                        # dup_frames=0 — 화면이 안 바뀌어도 1초 60번 그래픽카드에서 꺼내 압축하던 것을 새 그림일 때만 (모든 PC).
                        # 12-13 no9 같은 화면 실측: 리모트티 1초 14번 바뀜 ↔ 문뷰 4.4번 (같은 그림을 20장씩 꺼내 보내느라 꽉 찬 그래픽카드를 더 막음)
                        # 12-13 no11: 클라 16개가 싸워 CPU 100% 인데 화면은 1초 16번만 바뀜 — 같은 그림 44장 꺼내기·압축(문뷰 CPU 6~18%)을 게임에 돌려준다
                        sc = (",scale='min(%d,iw)':-2" % mw) if mw and cpu else ""   # 줄이기 (12-14). 30장 제한은 그대로 — 풀었더니 no17 이 30장·멈춤 0.05초 → 7~33장·멈춤 0.3초 (꽉 찬 그래픽카드에서 1초 60번 꺼내기가 게임을 막음)
                        inp = av.open("ddagrab=output_idx=0:framerate=%d:draw_mouse=0:dup_frames=0,hwdownload,format=bgra%s" % (min(fps, 30) if cpu else fps, sc), format="lavfi",   # CPU 압축이면 찍기도 30장 (꺼내기 반)
                                      container_options={"probesize": "32", "analyzeduration": "0"})   # 길게 살펴보지 않고 바로
                        VID_DDA[0] += 1
                        break
                    except Exception as ex:
                        if i == 0:
                            log("PyAV 찍기 열기 다시", repr(ex)[:80], "열린 찍기 %d" % VID_DDA[0])
                        if i == 7 or dead[0]:
                            raise
                        time.sleep(0.4)
                vs = inp.streams.video[0]
                enc, fmt, why = None, "bgra", []
                pyx = cpu                                  # 리모트티처럼: 찍은 장을 바로 CPU 로 꺼내 CPU 로 압축 — 그래픽카드 압축기(그래픽 메모리 200~400MB)를 안 씀 (12-13 no9)
                # ultrafast·일꾼 4 — superfast·6 보다 압축 CPU 가 절반 (집 PC 실측 장당 27→12ms). 13번처럼 CPU 100% 인 PC 에서 문뷰가 12~20% 먹던 것을 줄인다 (12-13)
                for name, opts in ([("libx264", {"preset": "ultrafast", "tune": "zerolatency", "threads": "4"})] if pyx else VID_ENC):
                    try:
                        w0, h0 = vs.codec_context.width, vs.codec_context.height
                        lv0 = ctl["lv"]
                        enc, fmt = mk_enc(name, opts, pyx, w0, h0, lv0)
                        spec[0] = (name, opts, pyx, w0, h0, lv0)
                        break
                    except Exception as ex:
                        why.append("%s %s" % (name, str(ex)[:60]))
                if not enc:
                    log("TCP 화면 압축기 없음", "; ".join(why))
                    dda_close(inp)
                    return None
                return inp, vs, enc, fmt
            except Exception:
                if inp:
                    dda_close(inp)
                raise

        def pyav_run(prep=None):
            """PyAV 쪽 (찍은 장을 CPU 로 꺼내 압축). 보는 중으로 올라가 그래픽카드 직접 압축이 준비되면 그걸 돌려준다."""
            inp, th, stop, f, fstart = None, None, [False], None, None
            try:
                prep = prep or pyav_open()
                if not prep:
                    dead[0] = True
                    return None
                inp, vs, enc, fmt = prep
                info(enc.name, enc.width, enc.height)
                q, cap = queue.Queue(2), [0]

                def rd():                                  # 찍기는 따로 — 압축·보내기가 밀려도 최신 장만 남긴다
                    try:
                        k32.SetThreadPriority(k32.GetCurrentThread(), 2)   # HIGHEST
                        for pkt in inp.demux(vs):
                            for fr in pkt.decode():
                                if stop[0] or dead[0]:
                                    return
                                cap[0] += 1
                                while True:
                                    try:
                                        q.put_nowait(fr)
                                        break
                                    except queue.Full:
                                        try:
                                            q.get_nowait()
                                        except queue.Empty:
                                            pass
                                if ctl["rate"] < fps:      # 미리 받기 — 천천히 찍는다 (바뀌면 바로 깸)
                                    ctl["ev"].clear()
                                    ctl["ev"].wait(1.0 / ctl["rate"])
                            if stop[0] or dead[0]:
                                return
                    except Exception as ex:
                        if not stop[0]:
                            log("TCP 화면 찍기 멈춤", repr(ex)[:120])
                            dead[0] = True
                th = threading.Thread(target=rd, daemon=True)
                th.start()
                k32.SetThreadPriority(k32.GetCurrentThread(), 2)
                pts, fstart, last_fr, t_enc = 0, None, None, 0.0
                me_ = {"t": time.time(), "s": 0.0, "n": 0, "ok": time.time()}
                while not dead[0]:
                    if way == "auto" and ctl["rate"] < 30 and has_av and (enc.name != "libx264" or other_fast()):   # 미리 받기로 내려감 — 그래픽카드 압축기(그래픽 메모리)를 놓는다. CPU 압축은 그대로 천천히 (F7·F8 바로 선명하게) · 다른 바둑판이 이 PC 를 빠르게 보면 찍기를 내준다 (한 번에 하나만 열림)
                        if f:
                            f.kill()
                        return None
                    if spec[0] and max(ctl["lv"], ctl["lv_me"]) != spec[0][5]:   # 바둑판이 화질 단계를 바꿈 (또는 이 PC 가 압축을 못 따라감)
                        nm_, op_, px_, w0_, h0_, old_ = spec[0]
                        lv_ = max(ctl["lv"], ctl["lv_me"])
                        try:
                            if VID_LV[old_][1] != VID_LV[lv_][1]:   # 크기가 바뀜 — 같은 압축기를 새 크기로 (첫 장이 키 장이라 바로 이어짐)
                                enc, fmt = mk_enc(nm_, op_, px_, w0_, h0_, lv_)
                                info(enc.name, enc.width, enc.height)
                            else:                          # 압축 양만 — 압축기를 그대로 두고 바로 바꾼다 (키 장 없이)
                                kb_ = int((kbps * 1.3 if px_ else kbps) * VID_LV[lv_][0])
                                enc.bit_rate, enc.max_bit_rate, enc.rc_buffer_size = kb_ * 1000, kb_ * 1000, kb_ * 500
                        except Exception as ex:
                            log("화질 단계 바꾸기 실패", repr(ex)[:120])
                        spec[0] = (nm_, op_, px_, w0_, h0_, lv_)
                    if ctl["rate"] >= 30 and ctl["lv"] == 0 and ctl["lv_me"] == 0 and ff_can() and not f and not fstart:
                        res = {}                           # 보는 중으로 올라감 — 그래픽카드 직접 압축을 뒤에서 준비 (그동안 이쪽이 계속 보냄)
                        fstart = threading.Thread(target=lambda r=res: r.update(f=ff_start(fps, kbps, ff_src())), daemon=True)
                        fstart.res = res
                        fstart.start()
                    if fstart and not fstart.is_alive():
                        f, fstart = fstart.res.get("f"), None
                        if f and ctl["rate"] >= 30:
                            return f                       # 준비됨 — 이제 그쪽으로 (첫 장이 키 장이라 바로 이어짐)
                        if f:
                            f.kill()
                            f = None
                    cap_ = float(VID_LV[max(ctl["lv"], ctl["lv_me"])][2])   # 밀리는 단계면 장수도 줄인다
                    if (enc.name == "libx264" and fps > 30) or cap_ < fps:   # CPU 압축(바쁜 PC)은 1초 30장까지 — 기다리는 동안 들어온 것 중 최신 장을 쓴다
                        lim_ = (15.0 if cpu_now() >= 97 else 30.0) if enc.name == "libx264" else float(fps)   # 절전을 풀어 게임이 CPU 를 다 쓰는 동안엔 15장으로 물러난다 (12-14 no17)
                        lim_ = min(lim_, cap_)
                        w_ = t_enc + 1 / lim_ - time.time()
                        if 0 < w_ < 0.08:
                            time.sleep(w_)
                    try:
                        fr = q.get(timeout=0.5)
                        last_fr = fr
                    except queue.Empty:            # 화면이 안 바뀌면 찍기가 장을 안 준다 — 1초에 한 번 마지막 그림을 다시 보내 끊긴 줄로 안 보이게 (30초 시간 초과)
                        if last_fr is None or time.time() - t_enc < 1.0:
                            continue
                        fr = last_fr
                    t_enc = time.time()
                    tw0 = time.perf_counter()
                    if fmt == "yuv420p":                   # 바둑판(SDL)은 HD 화면을 BT.709 로 그린다 — 기본값(BT.601)으로 바꾸면 초록·빨강이 어둡게 틀어졌다 (12-14 '흐리고 어둡다')
                        fr = fr.reformat(width=enc.width, height=enc.height, format=fmt, dst_colorspace="ITU709", dst_color_range="MPEG")
                    elif fmt != "bgra" or fr.width != enc.width:
                        fr = fr.reformat(width=enc.width, height=enc.height, format=fmt)
                    if want_key():
                        try:
                            import av as _av
                            fr.pict_type = _av.video.frame.PictureType.I
                        except Exception:
                            pass
                    fr.pts = pts
                    pts += 1
                    t1 = time.perf_counter()
                    pks = enc.encode(fr)
                    t2 = time.perf_counter()
                    if ctl["rate"] >= 30:                  # 약한 게임 PC — 바꾸기+압축이 장 간격을 못 따라가면 스스로 줄인다 (바둑판이 알아채기 전에)
                        me_["s"] += t2 - tw0
                        me_["n"] += 1
                        if time.time() - me_["t"] >= 2.0:
                            avg_ = me_["s"] / me_["n"]
                            gap_ = 1.0 / min(float(fps), float(VID_LV[max(ctl["lv"], ctl["lv_me"])][2]), 30.0 if enc.name == "libx264" else float(fps))
                            if avg_ > gap_ * 0.6 and ctl["lv_me"] < VID_LV_SMALL:   # 못 따라가면 바로 (2초 두 번 기다렸더니 그동안 렉 — 12-18 베타)   # 크기를 줄여야 압축이 가벼워진다 — 바로 1920 단계로
                                ctl["lv_me"] = VID_LV_SMALL
                                me_["ok"] = time.time()
                                me_["dn"] = me_.get("dn", 0) + 1   # 줄인 횟수 — 여러 번이면 원래 크기로 돌아가기까지 더 오래 기다린다
                                log("이 PC 가 압축을 못 따라감 (장당 %.0fms) — 스스로 단계 %d (1920)" % (avg_ * 1000, VID_LV_SMALL))
                            elif avg_ < gap_ * 0.5 and ctl["lv_me"] > 0:    # 줄인 크기에서 여유 있으면 기다렸다 원래 크기로 — 무거우면 4초 만에 다시 줄고 다음엔 두 배 기다림
                                # 12-18 베타 제보 '흐릿한 게 자주': 0.12(장당 4ms)는 줄여도 색 바꾸기 비용이 그대로라 바쁜 게임 PC 에선 안 와서
                                # 22대 기록에 줄임 18번·되돌림 0번 — 한 번 줄면 1920·압축 양 40% 로 계속 흐렸다 (그래픽카드 압축으로도 못 넘어감)
                                if time.time() - me_["ok"] >= min(600, 20 * 2 ** (me_.get("dn", 1) - 1)):
                                    ctl["lv_me"] = 0
                                    me_["ok"] = time.time()
                                    log("압축 여유 생김 (장당 %.0fms) — 원래 크기로" % (avg_ * 1000))
                            else:
                                me_["ok"] = time.time()
                            me_.update(t=time.time(), s=0.0, n=0)
                    for pk in pks:
                        vsend(bytes(pk))
                    n_cap, cap[0] = cap[0], 0
                    tick(n_cap, t2 - t1, time.perf_counter() - t2, "꺼내기")
                return None
            finally:
                stop[0] = True
                if fstart:                                 # 켜는 중이었거나 다 켜졌는데 아직 안 넘겨받음
                    ff_reap(fstart, fstart.res)
                if th:
                    th.join(2)
                try:
                    if inp:
                        dda_close(inp)
                except Exception:
                    pass

        while not dead[0]:
            f = None
            if way in FF_SRC:                              # 시험: 그 방식만 (안 되면 끝)
                f = None
                for enc in ([FF["enc"]] if FF["enc"] else []) + [e for e in FF_OPTS if e != FF["enc"]]:
                    f = FFStream(enc, fps, kbps, way)
                    t0 = time.time()
                    while not f.ready and not f.dead and time.time() - t0 < 15:   # 바쁜 PC 에선 첫 장까지 몇 초 걸린다
                        time.sleep(0.02)
                    if f.ready:
                        break
                    log("시험 방식 안 됨", way, enc, " / ".join(f.err))
                    f.kill()
                    f = None
                if not f:
                    break
                f.gpu_high()
            elif way == "auto" and ctl["rate"] >= 30 and not has_av:   # PyAV 없음 — 바로 그래픽카드 직접 압축
                f = ff_start(fps, kbps, ff_src(), wait=10)
            if not f:
                if not has_av:                             # PyAV 없음 (no3): 미리 받기는 안 보냄 (그래픽 메모리 아끼기), 보기만 그래픽카드 직접
                    if ctl["rate"] < 30:
                        ctl["ev"].clear()
                        ctl["ev"].wait(1.0)
                        continue
                    break
                if way == "gdi":
                    lite_run()
                    break
                if way == "auto":                          # 미리 받기, 또는 처음부터 보는 중이어도 — 가벼운 방식으로 바로 그림을 보내면서 그래픽카드 직접 압축을 뒤에서 준비
                    p_ = None
                    if ctl["rate"] < 30 and not other_fast() and not VID_DDA[0]:   # 미리 받기도 처음부터 찍기+CPU 압축으로 천천히 (1초 VID_IDLE 장) — 예전엔 1초 1장 GDI 로 받다가 F7·F8 순간에야 빠른 방식을 열어
                        try:                               # 넘길 때마다 0.4초 멈춤 + 1~2초 뚝뚝 (마우스가 안 따라오고 누른 게 끌기처럼 보임, 12-15 사용자)
                            p_ = pyav_open(cpu=True)
                        except Exception as ex:
                            log("미리 받기 빠른 방식 못 엶 — 가벼운 방식으로", repr(ex)[:80])
                    if p_:
                        f = pyav_run(p_)
                    else:
                        r = lite_run()
                        f = pyav_run(r[1]) if isinstance(r, tuple) else (pyav_run() if r == "pyav" else r)
                else:
                    f = pyav_run()
            if f:
                try:
                    ff_pump(f)
                finally:
                    f.kill()
    except Exception as e:
        if not isinstance(e, (OSError, ConnectionError)):
            log("TCP 화면 오류", repr(e)[:160])
    finally:
        dead[0] = True
        try:
            with pub["lk"]:
                pub["end"] = True
                subs_ = list(pub["subs"])
            if VID_PUB["p"] is pub:
                VID_PUB["p"] = None
            for sb_ in subs_:                              # 나눠 받던 곳들도 끝 — 바둑판이 잠시 뒤 다시 열면 그중 하나가 새로 찍는다
                try:
                    sb_["q"].put_nowait(None)
                except Exception:
                    pass
        except NameError:                                  # pub 을 만들기 전에 끝남
            pass
        try:
            if vu[0]:
                log("UDP 화면 끝", vu[0].st)
                vu[0].close()
        except Exception:
            pass
        try:
            VID_CTLS.remove(ctl)
        except Exception:
            pass
        try:
            if s:
                s.close()
        except Exception:
            pass
        VID_LIVE[0] -= 1
        if VID_LIVE[0] <= 0:
            vid_prio(False)


INLAG = {"n": 0, "max": 0.0, "drop": 0, "slow": 0.0, "b0": float("inf"), "b1": float("inf"), "bt": 0.0}   # 조작이 이 PC 에서 얼마나 늦게 처리되나 (12-15)


def inlag_note(ev):
    """바둑판이 보낸 때(ts, 그쪽 시계 ms)와 받은 때의 차이 — 두 PC 시계가 달라도 '가장 빨랐던 것'을 바닥으로 빼면 밀린 시간만 남는다."""
    ts = ev.pop("ts", None)
    if not isinstance(ts, (int, float)):
        return
    w, now = INLAG, time.time() * 1000
    d = now - ts
    if now - w["bt"] > 30000:                              # 바닥값은 최근 30~60초 것만 (시계가 조금씩 어긋나도 따라가게)
        w["b0"], w["b1"], w["bt"] = w["b1"], d, now
    w["b1"] = min(w["b1"], d)
    w["n"] += 1
    w["max"] = max(w["max"], d - min(w["b0"], w["b1"]))


AG_FOCUS = [None]                                          # 지금 중계에 붙은 수신의 상태 (UDP 로 온 조작이 쓴다)
INQ = {"lk": threading.Lock(), "b": {}}                    # 바둑판별 조작 번호 — 같은 조작이 UDP 직통·중계 두 길로 온다
INQ_HOLD = 0.25                                            # 앞 누름·뗌이 안 왔으면 이만큼만 기다렸다 그냥 누른다


def inp_do(ev, focus):
    t1 = time.perf_counter()
    try:
        do_input(crop_input(ev, focus.get("rect")))
    except Exception as e:
        log("조작 실패", repr(e))
    INLAG["slow"] = max(INLAG["slow"], (time.perf_counter() - t1) * 1000)
    focus["ev"].set()                                      # 누른 결과를 바로 찍어 보낸다


def inp_take(ev, focus, via):
    """조작 하나. 바둑판(1.92~)은 같은 조작을 UDP 직통과 중계 두 길로 보낸다 — 먼저 온 것만 누르고 늦게 온 것은 버린다
    (12-17: 중계를 거치면 0.1~0.3초 늦는 때가 잦았다). 이동은 최신만, 누름·뗌·키·휠은 보낸 순서대로 (앞 것이 0.25초 안 오면 그냥)."""
    q, bid = ev.get("q"), ev.get("bid")
    if not isinstance(q, int) or not bid:                  # 옛 바둑판 — 중계로만 온다
        inlag_note(ev)
        inp_do(ev, focus)
        return
    import collections
    with INQ["lk"]:
        b = INQ["b"].get(bid)
        if b is None:
            if len(INQ["b"]) > 16:
                INQ["b"].clear()
            b = INQ["b"][bid] = {"done": set(), "dq": collections.deque(), "mq": -1, "ord": None, "hold": {}}
        if q in b["done"]:
            INLAG["dup"] = INLAG.get("dup", 0) + 1
            return
        b["done"].add(q)
        b["dq"].append(q)
        while len(b["dq"]) > 4096:
            b["done"].discard(b["dq"].popleft())
        INLAG[via] = INLAG.get(via, 0) + 1                 # 어느 길이 먼저 닿았나
        inlag_note(ev)
        if ev.get("t") == "m":
            if q > b["mq"]:
                b["mq"] = q
                inp_do(ev, focus)
            else:
                INLAG["drop"] += 1
            return
        pd = ev.get("pd")
        if b["ord"] is not None and q < b["ord"] and (ev.get("t") in ("d", "w") or ev.get("t") == "k" and ev.get("d")):
            INLAG["drop"] += 1                             # 뒤 조작(뗌 등)을 이미 눌렀는데 이제 온 누름 — 누르면 눌린 채로 남는다, 버림
            return
        if b["ord"] is None or not isinstance(pd, int) or pd <= b["ord"]:
            inp_do(ev, focus)
            b["ord"] = q if b["ord"] is None else max(b["ord"], q)
            inp_release(b, focus, False)
            return
        b["hold"][q] = (ev, time.time())
        INLAG["hold"] = INLAG.get("hold", 0) + 1
    threading.Timer(INQ_HOLD + 0.02, inp_flush, args=(bid, focus)).start()


def inp_release(b, focus, force):
    """기다리던 누름·뗌 중 이제 차례가 된 것 (force: 너무 오래 기다린 것도) — 번호 순서대로."""
    while b["hold"]:
        now = time.time()
        q = min(b["hold"])
        ev, t0 = b["hold"][q]
        if ev.get("pd", -1) <= b["ord"] or (force and now - t0 >= INQ_HOLD):
            b["hold"].pop(q)
            inp_do(ev, focus)
            b["ord"] = max(b["ord"], q)
            continue
        break


def inp_flush(bid, focus):
    with INQ["lk"]:
        b = INQ["b"].get(bid)
        if b:
            inp_release(b, focus, True)


def inp_udp(body):
    """UDP 직통으로 온 조작 (화면을 받는 바둑판이 보냄 — 그 화면 연결의 열쇠가 맞는 것만 여기 온다)."""
    f = AG_FOCUS[0]
    if not f or not f.get("alive"):
        return
    try:
        ev = json.loads(body.decode("utf-8"))
    except Exception:
        return
    if isinstance(ev, dict) and ev.get("t") in ("d", "u", "w", "r", "k", "m"):
        inp_take(ev, f, "udp")


def agent_reader(s, focus):
    """중계가 보내는 "크게 보내줘(폭)/그만(0)" 을 듣는다."""
    buf = b""
    try:                                                   # 조작 받기는 게임보다 먼저 — CPU 100% 인 PC 에서 마우스가 밀려 쌓이지 않게 (12-15 '연달아 누르면 렉이 쌓임')
        import ctypes
        ctypes.windll.kernel32.SetThreadPriority(ctypes.windll.kernel32.GetCurrentThread(), 2)
    except Exception:
        pass
    try:
        while True:
            try:
                chunk = s.recv(65536)
            except socket.timeout:
                continue
            if not chunk:
                break
            buf += chunk
            msgs = []
            while len(buf) >= 4:
                (n,) = struct.unpack(">I", buf[:4])
                if n < 1 or n > MAX_MSG:
                    raise ConnectionError("이상한 길이")
                if len(buf) < 4 + n:
                    break
                msgs.append((buf[4], buf[5:4 + n]))
                buf = buf[4 + n:]
            evs = {}
            for i, (typ, body) in enumerate(msgs):
                if typ == T_INPUT:
                    try:
                        evs[i] = json.loads(body.decode("utf-8"))
                    except Exception:
                        evs[i] = None
            last_pos = max((i for i, e in evs.items() if isinstance(e, dict) and "x" in e), default=-1)
            for i, (typ, body) in enumerate(msgs):
                if typ == T_FOCUS:
                    f = json.loads(body.decode("utf-8"))
                    focus["w"] = max(0, min(BIG_MAXW, int(f.get("w") or 0)))
                    focus["crop"] = bool(f.get("crop")) and bool(focus["w"])
                    focus["moon"] = bool(f.get("moon"))
                    focus["ev"].set()
                elif typ == T_UPDATE:
                    self_update(body)
                elif typ == T_VID:                         # TCP 화면 보내기 시작 — 새 연결로 따로
                    threading.Thread(target=vid_send, args=(focus.get("cfg"), json.loads(body.decode("utf-8"))),
                                     daemon=True).start()
                elif typ == T_MON:                         # 바둑판에서 정한 새로고침 주기·화질
                    f = json.loads(body.decode("utf-8"))
                    focus["mon"] = (int(f.get("ms") or 0), int(f.get("q") or 0))
                    focus["ev"].set()
                elif typ == T_FILE:                        # 파일 주고받기 — 따로 도는 일꾼에게
                    if focus.get("fq"):
                        focus["fq"].put(body)
                elif typ == T_INPUT:
                    ev = evs.get(i)
                    if not isinstance(ev, dict):
                        continue
                    if ev.get("t") == "m" and i < last_pos:   # 뒤에 더 새 위치가 벌써 와 있다 — 밀린 이동은 건너뛰고 최신 자리로 (누름·뗌은 하나도 안 버림)
                        INLAG["drop"] += 1
                        continue
                    inp_take(ev, focus, "tcp")
    except Exception:
        pass
    focus["alive"] = False
    focus["ev"].set()


def crop_input(ev, rect):
    """클라 하나만 보는 중이면, 큰 창에서의 위치(그 클라 안 비율)를 화면 전체 비율로 바꾼다."""
    if rect and "x" in ev and "y" in ev and not ev.get("abs"):
        ev["x"] = rect[0] + float(ev["x"]) * rect[2]
        ev["y"] = rect[1] + float(ev["y"]) * rect[3]
    return ev


def client_rect_under_cursor(hwnd=None):
    """마우스가 올라가 있는 창(또는 hwnd)의 '안쪽'(게임 화면) 자리 — 진짜 픽셀. 클라 하나로 보기 어려우면 None."""
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.WindowFromPoint.restype = ctypes.c_void_p
    u.WindowFromPoint.argtypes = [wintypes.POINT]
    u.GetAncestor.restype = ctypes.c_void_p
    u.GetAncestor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    u.IsWindow.argtypes = u.IsWindowVisible.argtypes = u.IsIconic.argtypes = [ctypes.c_void_p]
    u.GetClientRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.RECT)]
    u.ClientToScreen.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.POINT)]
    if not hwnd:
        pt = wintypes.POINT()
        u.GetCursorPos(ctypes.byref(pt))
        hwnd = u.GetAncestor(u.WindowFromPoint(pt), 2)          # GA_ROOT — 그 창의 맨 위 창
    if not hwnd or not u.IsWindow(hwnd) or not u.IsWindowVisible(hwnd) or u.IsIconic(hwnd):
        return None, None
    r = wintypes.RECT()
    u.GetClientRect(hwnd, ctypes.byref(r))
    p = wintypes.POINT(0, 0)
    u.ClientToScreen(hwnd, ctypes.byref(p))
    W, H = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
    x0, y0 = max(0, p.x), max(0, p.y)
    x1, y1 = min(W, p.x + r.right), min(H, p.y + r.bottom)
    w, h = x1 - x0, y1 - y0
    if w < 160 or h < 120 or w * h > W * H * 0.6:           # 너무 작거나 화면 거의 전체(바탕화면 등)면 안 자른다
        return None, None
    return hwnd, (x0, y0, w, h)


UPD_WAIT = {"code": None, "t": 0.0, "th": None}
UPD_WAIT_MAX = 1800         # 1:1 로 보는 중이면 업데이트를 미루는 가장 긴 시간 (초)


def vid_watched():
    """지금 누가 이 PC 를 1:1(빠르게)로 보고 있나 — 그동안 다시 켜면 보던 화면·조작이 끊긴다."""
    p_ = VID_PUB["p"]
    return bool(p_ and not p_["end"] and p_["ctl"]["rate"] >= 30)


def upd_wait_loop():
    """미뤄 둔 업데이트: 1:1 보기가 끝나고 5초 조용하면 (늦어도 30분 뒤) 바꾼다."""
    calm = 0
    while UPD_WAIT["code"]:
        time.sleep(1)
        calm = 0 if vid_watched() else calm + 1
        if calm >= 5 or time.time() - UPD_WAIT["t"] > UPD_WAIT_MAX:
            code, UPD_WAIT["code"] = UPD_WAIT["code"], None
            log("미뤄 둔 업데이트 시작", "보기 끝남" if calm >= 5 else "30분 지남")
            self_update(code, now=True)
    UPD_WAIT["th"] = None


def self_update(code, now=False):
    """중계가 보낸 새 moonview.py 로 바꾸고 이 수신을 다시 켠다. 파일이 깨졌으면 아무것도 안 바꾼다.
    누가 1:1 로 보고 있으면 그 보기가 끝날 때까지 미룬다 (보던 화면·조작이 업데이트로 끊기지 않게 — 12-17)."""
    import shutil, subprocess
    try:
        new = file_version(code)
        if not new:
            raise ValueError("버전 표시가 없음")
        compile(code, "moonview.py", "exec")
    except Exception as e:
        log("업데이트 거절 — 받은 파일이 이상함", repr(e))
        return
    if new == VERSION:
        return
    if not now and vid_watched():
        if not UPD_WAIT["code"]:
            UPD_WAIT["t"] = time.time()
            log("업데이트 미룸 — 1:1 로 보는 중", VERSION, "→", new)
        UPD_WAIT["code"] = code                            # 그사이 더 새 것이 오면 그것으로
        if not UPD_WAIT["th"]:
            UPD_WAIT["th"] = threading.Thread(target=upd_wait_loop, daemon=True)
            UPD_WAIT["th"].start()
        return
    path = os.path.abspath(__file__)
    try:
        tmp = "%s.new%d" % (path, os.getpid())
        with open(tmp, "wb") as f:
            f.write(code)
        try:
            shutil.copy2(path, path[:-3] + "_prev.py")       # 바로 전 버전은 moonview_prev.py 로 남겨 둔다
        except Exception:
            pass
        try:
            os.replace(tmp, path)
        except PermissionError:                            # 누가 붙잡고 있음 (회사 PC 에서 겪음) — 이름만 바꿔 치우고 넣기
            os.replace(path, "%s_old%d.py" % (path[:-3], int(time.time())))
            os.replace(tmp, path)
        log("업데이트 받음", VERSION, "→", new, "— 다시 켠다")
        subprocess.Popen([sys.executable, path] + sys.argv[1:], cwd=os.path.dirname(path),
                         creationflags=0x00000008 | 0x00000200, close_fds=True)   # 따로 떨어진 새 프로세스로
    except Exception as e:
        log("업데이트 실패", repr(e))
        return
    os._exit(0)


# 방향키·Home·Del 처럼 "확장키" 표시가 있어야 제대로 먹는 키들
EXT_VK = {0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E, 0x5B, 0x5C, 0x5D, 0x6F, 0x90, 0xA3, 0xA5}
BTN = {1: (0x0002, 0x0004), 2: (0x0020, 0x0040), 3: (0x0008, 0x0010)}   # 왼쪽·가운데·오른쪽 (누름, 뗌)


def agent_leave():
    """바둑판에서 빼기 — 이 PC 의 화면 보내기를 끄고, 다시 켜지지 않게 한다 (지킴이·2분 작업이 켜도 바로 끝난다)."""
    import subprocess, winreg
    save_cfg_items({"agent_off": True, "acct_board": False})
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, "MoonViewAgent")
    except OSError:
        pass
    try:
        subprocess.run(["schtasks", "/Delete", "/TN", "MoonViewAgent", "/F"], capture_output=True, creationflags=0x08000000, timeout=20)
    except Exception:
        pass
    log("바둑판에서 빠짐 — 화면 보내기를 끄고 자동 시작을 지움")
    os._exit(0)


# ── SYSTEM 누르기 도우미 (12-16 사용자: '크롬에서는 클릭이 되는데 문뷰에서는 경고문 뜨고부터 안 눌러져') ──
# no5 에 SmartScreen 경고가 뜨자 관리자로 도는 수신의 클릭을 윈도우가 막았다(더 높은 권한 창). 크롬 원격은 SYSTEM 으로 눌러서 됨.
# 지킴이(SYSTEM)가 로그인한 세션에 도우미를 띄우고, 수신은 조작을 이름 붙은 관(파이프)으로 넘긴다.
# 관은 SYSTEM 이 만들어 관리자·SYSTEM 만 쓸 수 있다 (윈도우 기본 — 보통 사용자 프로그램은 못 씀).
INP = {"c": None, "t": 0.0}


def inp_pipe(sid=None):
    import ctypes
    if sid is None:
        n = ctypes.c_ulong()
        ctypes.windll.kernel32.ProcessIdToSessionId(ctypes.windll.kernel32.GetCurrentProcessId(), ctypes.byref(n))
        sid = n.value
    return r"\\.\pipe\MoonViewInp%d" % sid


def inp_send(ev):
    """조작 하나를 SYSTEM 도우미에게 — 못 넘기면 False (그럼 수신이 직접 누른다)."""
    if IS_SYS[0] or ROLE != "agent":
        return False
    c = INP["c"]
    if c is None:
        if time.time() - INP["t"] < 5:
            return False
        INP["t"] = time.time()
        try:
            from multiprocessing.connection import Client
            c = INP["c"] = Client(inp_pipe(), family="AF_PIPE")
            log("SYSTEM 누르기 도우미에 붙음 — 경고창(SmartScreen 등) 같은 높은 권한 창도 눌린다")
        except Exception:
            return False
    try:
        c.send_bytes(json.dumps(ev).encode("utf-8"))
        return True
    except Exception as e:
        log("SYSTEM 누르기 도우미와 끊김 — 직접 누름", repr(e)[:80])
        INP["c"] = None
        try:
            c.close()
        except Exception:
            pass
        return False


def run_inp():
    """SYSTEM 누르기 도우미 (지킴이가 로그인한 세션에 띄움): 수신이 넘긴 조작을 지금 앞 화면에서 누른다."""
    import ctypes
    from multiprocessing.connection import Listener
    if not is_system():
        return
    k = ctypes.windll.kernel32
    k.CreateMutexW.restype = ctypes.c_void_p
    h = k.CreateMutexW(None, True, "Local\\MoonViewInp")
    if h and k.GetLastError() == 183:
        return
    IS_SYS[0] = True
    me = os.path.abspath(__file__)
    mt = os.path.getmtime(me)

    def watch():                                           # 업데이트되면 끝 — 지킴이가 새 코드로 다시 띄운다
        while os.path.getmtime(me) == mt:
            time.sleep(3)
        log("moonview.py 가 바뀜 — 누르기 도우미 끝")
        os._exit(0)
    threading.Thread(target=watch, daemon=True).start()
    ls = Listener(inp_pipe(), family="AF_PIPE")
    log("누르기 도우미 시작 (SYSTEM)", VERSION, inp_pipe())

    def serve(c):
        try:
            while True:
                ev = json.loads(c.recv_bytes(4096))
                if isinstance(ev, dict) and ev.get("t") in ("d", "u", "w", "r", "k", "m"):   # 마우스·키만 (복사 글·나가기는 수신이)
                    do_input(ev)
                elif isinstance(ev, dict) and ev.get("t") == "gamequit":   # 수신이 못 끈(권한 높은) 리니지M 클라
                    do_input(ev)
        except (EOFError, OSError):
            pass
        except Exception as e:
            log("누르기 도우미 오류", repr(e)[:120])
        finally:
            c.close()
    while True:
        try:
            threading.Thread(target=serve, args=(ls.accept(),), daemon=True).start()
        except Exception as e:
            log("누르기 도우미 받기 오류", repr(e)[:120])
            time.sleep(1)


def game_quit():
    """리니지M 클라를 모두 끈다 (자리 단추 '리니지M 종료', 12-17). (끈 수, 못 끈 수)."""
    import ctypes
    k = ctypes.WinDLL("kernel32")                          # 따로 불러서 — 다른 곳의 restype 설정과 안 섞이게
    k.OpenProcess.restype = ctypes.c_void_p
    k.TerminateProcess.argtypes = (ctypes.c_void_p, ctypes.c_uint)
    k.CloseHandle.argtypes = (ctypes.c_void_p,)
    ok = bad = 0
    for pid, n in proc_names().items():
        if n != "lineagem.exe":
            continue
        h = k.OpenProcess(0x0001, False, pid)              # PROCESS_TERMINATE
        if h and k.TerminateProcess(h, 1):
            ok += 1
        else:
            bad += 1
        if h:
            k.CloseHandle(h)
    return ok, bad


def agent_cmd(t):
    """자리 단추의 PC 명령 (바둑판이 확인을 받고 보낸다): reboot = 컴퓨터 재시작, gamequit = 리니지M 클라 모두 끄기."""
    import subprocess
    try:
        if t == "reboot":
            log("컴퓨터 재시작 — 바둑판 자리 단추 (10초 뒤)")
            subprocess.Popen(["shutdown", "/r", "/f", "/t", "10", "/c", "Moon Viewer 에서 재시작합니다"], creationflags=NOWIN)
        elif t == "gamequit":
            ok, bad = game_quit()
            log("리니지M 종료 — 바둑판 자리 단추", "끔 %d개" % ok, "못 끔 %d개" % bad if bad else "",
                "(SYSTEM 도우미에게 넘김)" if bad and not IS_SYS[0] and inp_send({"t": "gamequit"}) else "")
    except Exception as e:
        log("자리 단추 명령 실패", t, repr(e)[:120])


TGT = {"pid": {}, "seen": set()}                          # 누를 창의 프로그램이 관리자로 도나 (pid → (관리자, 이름, 잰 때))


def tgt_high(ev):
    """이 조작이 갈 창(마우스는 누를 자리 밑, 키는 앞 창)이 관리자·SYSTEM 프로그램이면 True — 모르면 True(도우미로).
    12-22 2.25 사용자: '몇몇 클라는 그 PC 에서 관리자 권한으로 실행해야만 클릭이 된다' — 관리자로 안 켠 클라는
    SYSTEM 도우미가 누른 것이 안 먹었다. 그런 창은 수신(관리자)이 직접 누른다 (12-16 도우미 전처럼)."""
    import ctypes
    from ctypes import wintypes as W
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    try:
        if "x" in ev:
            pt = W.POINT(int(min(1.0, max(0.0, float(ev["x"]))) * (u.GetSystemMetrics(0) - 1)),
                         int(min(1.0, max(0.0, float(ev["y"]))) * (u.GetSystemMetrics(1) - 1)))
            hw = u.WindowFromPoint(pt)
        else:
            hw = u.GetForegroundWindow()
        if not hw:
            return True
        hw = u.GetAncestor(hw, 2) or hw                    # GA_ROOT
        pid = W.DWORD()
        u.GetWindowThreadProcessId(hw, ctypes.byref(pid))
        pid = pid.value
        c = TGT["pid"].get(pid)
        if not c or time.time() - c[2] > 30:
            high, nm = True, "?"
            k.OpenProcess.restype = ctypes.c_void_p
            h = k.OpenProcess(0x1000, False, pid)         # PROCESS_QUERY_LIMITED_INFORMATION — 읽기만
            if h:
                try:
                    buf, n = ctypes.create_unicode_buffer(520), W.DWORD(520)
                    if k.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, buf, ctypes.byref(n)):
                        nm = os.path.basename(buf.value)
                    tok = ctypes.c_void_p()
                    if ctypes.windll.advapi32.OpenProcessToken(ctypes.c_void_p(h), 0x0008, ctypes.byref(tok)):   # TOKEN_QUERY
                        el, rl = W.DWORD(), W.DWORD()
                        if ctypes.windll.advapi32.GetTokenInformation(tok, 20, ctypes.byref(el), 4, ctypes.byref(rl)):   # TokenElevation
                            high = bool(el.value)
                        k.CloseHandle(tok)
                finally:
                    k.CloseHandle(ctypes.c_void_p(h))
            c = TGT["pid"][pid] = (high, nm, time.time())
        if pid not in TGT["seen"]:                         # 프로그램마다 한 번만 기록
            TGT["seen"].add(pid)
            log("누를 창", c[1], "pid", pid, "관리자" if c[0] else "보통 권한", "→", "도우미(SYSTEM)가 누름" if c[0] else "수신이 직접 누름")
        return c[0]
    except Exception as e:
        log("누를 창 알아보기 실패", repr(e)[:80])
        return True


FG = {"t": 0.0}


def fg_first(ev):
    """누를 자리의 창이 앞 창이 아니면 먼저 앞으로 올린다 — 12-23 사용자 '한 번 누르면 안 먹고 한 번 더 눌러야 먹는다':
    뒤에 있던 게임 창은 첫 클릭을 창 올리기에만 쓰고 버린다. 빈 키(0xE8, 아무 뜻 없음)를 눌렀다 떼야 윈도우가 앞 창 바꾸기를 허락한다."""
    import ctypes
    from ctypes import wintypes as W
    u = ctypes.windll.user32
    try:
        pt = W.POINT(int(min(1.0, max(0.0, float(ev["x"]))) * (u.GetSystemMetrics(0) - 1)),
                     int(min(1.0, max(0.0, float(ev["y"]))) * (u.GetSystemMetrics(1) - 1)))
        u.WindowFromPoint.restype = u.GetAncestor.restype = u.GetForegroundWindow.restype = ctypes.c_void_p
        u.GetAncestor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        hw = u.WindowFromPoint(pt)
        root = u.GetAncestor(hw, 2) if hw else None
        fg = u.GetForegroundWindow()
        if not root or root == fg or (fg and u.GetAncestor(fg, 2) == root):
            return
        u.keybd_event(0xE8, 0, 0, 0)
        u.keybd_event(0xE8, 0, 0x0002, 0)
        u.SetForegroundWindow.argtypes = [ctypes.c_void_p]
        ok = u.SetForegroundWindow(root)
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < 0.08 and u.GetForegroundWindow() != root:
            time.sleep(0.005)
        if time.time() - FG["t"] > 10:                     # 너무 자주 쓰지 않게 10초에 한 줄
            FG["t"] = time.time()
            nm = ctypes.create_unicode_buffer(128)
            u.GetClassNameW(ctypes.c_void_p(root), nm, 128)
            log("누를 창이 뒤에 있어 먼저 앞으로 올림", nm.value, "됨" if u.GetForegroundWindow() == root else "안 됨(%s)" % ok, "%.0fms" % ((time.perf_counter() - t0) * 1000))
    except Exception as e:
        log("앞으로 올리기 실패", repr(e)[:80])


def do_input(ev):
    """보는 쪽이 큰 창에서 한 조작을 이 PC 에서 그대로 한다. x·y 는 화면 비율(0~1) — 주 모니터 기준."""
    if ev.get("t") == "leave":
        threading.Thread(target=agent_leave, daemon=True).start()
        return
    t = ev.get("t")
    if t in ("reboot", "gamequit"):                        # 자리 단추의 PC 명령 — 누르기가 아니다
        threading.Thread(target=agent_cmd, args=(t,), daemon=True).start()
        return
    if t == "clip":                                        # 바둑판 PC 의 클립보드 → 이 PC (붙여넣기 전에)
        agent_clip_in(ev)
        return
    CLIP["inp"] = time.time()
    if t == "d" and "x" in ev and ROLE == "agent" and not IS_SYS[0]:
        fg_first(ev)
    if (t not in ("d", "u", "w", "m", "k") or IS_SYS[0] or ROLE != "agent" or tgt_high(ev)) and inp_send(ev):   # SYSTEM 누르기 도우미가 대신 누른다 (관리자 창만)
        return
    input_desk()
    import ctypes
    u = ctypes.windll.user32
    if "x" in ev:
        x = int(min(1.0, max(0.0, float(ev["x"]))) * 65535)
        y = int(min(1.0, max(0.0, float(ev["y"]))) * 65535)
        u.mouse_event(0x8001, x, y, 0, 0)                   # MOVE | ABSOLUTE
    if t in ("d", "u") and int(ev.get("b", 0)) in BTN:
        u.mouse_event(BTN[int(ev["b"])][0 if t == "d" else 1], 0, 0, 0, 0)
    elif t == "w":
        u.mouse_event(0x0800, 0, 0, int(ev.get("d", 0)), 0)  # 바퀴 (+120 위, -120 아래)
    elif t == "r":                                         # 1:1 에 들어올 때: 눌린 채 남은 단추만 뗀다 (안 눌린 단추를 떼면 게임이 클릭으로 볼 수 있어 그건 안 함)
        gone = []
        for vk, b in ((0x01, 1), (0x02, 3), (0x04, 2)):
            if u.GetAsyncKeyState(vk) & 0x8000:
                u.mouse_event(BTN[b][1], 0, 0, 0, 0)
                gone.append(b)
        if gone:
            log("1:1 들어올 때 눌린 채였던 마우스 단추를 뗌", gone)
        # 12-22 2.23 (사무실 '화면은 나오는데 클릭이 안 됨, 크롬 원격 들어갔다 나오면 됨'): 눌린 채 남은 Ctrl·Alt·Shift·윈도우 키도 뗀다.
        # 실제로 눌린 것만 — Alt·윈도우 키는 그냥 떼면 메뉴·시작 메뉴가 열리니 빈 키(0xE8, 아무 뜻 없음)를 먼저 눌렀다 뗀다
        held = [vk for vk in (0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0x5B, 0x5C) if u.GetAsyncKeyState(vk) & 0x8000]
        if held:
            if any(vk in (0xA4, 0xA5, 0x5B, 0x5C) for vk in held):
                u.keybd_event(0xE8, 0, 0, 0)
                u.keybd_event(0xE8, 0, 0x0002, 0)
            for vk in held:
                u.keybd_event(vk, u.MapVirtualKeyW(vk, 0) & 0xFF, 0x0002 | (0x0001 if vk in EXT_VK or vk in (0xA3, 0xA5, 0x5B, 0x5C) else 0), 0)
            log("1:1 들어올 때 눌린 채였던 키를 뗌", ["%02X" % vk for vk in held])
    elif t == "k":
        vk = int(ev.get("v", 0)) & 0xFF
        if vk:
            flags = (0 if ev.get("d") else 0x0002) | (0x0001 if vk in EXT_VK else 0)
            u.keybd_event(vk, u.MapVirtualKeyW(vk, 0) & 0xFF, flags, 0)


CLIP = {"inp": 0.0, "last": None}                         # 마지막으로 조작받은 때 · 마지막으로 주고받은 복사 글
CLIP_MAX = 500_000                                         # 이보다 긴 글은 안 넘긴다 (한 번에 보내는 크기 한도 안)


def clip_get():
    """윈도우 클립보드의 글 (없거나 못 열면 None)."""
    import ctypes
    from ctypes import wintypes
    u, k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
    u.GetClipboardData.restype = ctypes.c_void_p
    u.GetClipboardData.argtypes = [wintypes.UINT]
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = [ctypes.c_void_p]
    k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    if not u.IsClipboardFormatAvailable(13):               # CF_UNICODETEXT
        return None
    for _ in range(10):
        if u.OpenClipboard(None):
            break
        time.sleep(0.02)
    else:
        return None
    try:
        h = u.GetClipboardData(13)
        p = k.GlobalLock(h) if h else None
        if not p:
            return None
        try:
            return ctypes.wstring_at(p)
        finally:
            k.GlobalUnlock(h)
    finally:
        u.CloseClipboard()


def clip_set(text):
    """윈도우 클립보드에 글을 넣는다."""
    import ctypes
    from ctypes import wintypes
    u, k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
    u.SetClipboardData.restype = ctypes.c_void_p
    u.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
    k.GlobalAlloc.restype = ctypes.c_void_p
    k.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = [ctypes.c_void_p]
    k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    k.GlobalFree.argtypes = [ctypes.c_void_p]
    data = text.encode("utf-16-le") + b"\0\0"
    for _ in range(10):
        if u.OpenClipboard(None):
            break
        time.sleep(0.02)
    else:
        return False
    try:
        u.EmptyClipboard()
        h = k.GlobalAlloc(0x0002, len(data))               # GMEM_MOVEABLE
        p = k.GlobalLock(h) if h else None
        if not p:
            return False
        ctypes.memmove(p, data, len(data))
        k.GlobalUnlock(h)
        if not u.SetClipboardData(13, h):
            k.GlobalFree(h)
            return False
        return True
    finally:
        u.CloseClipboard()


def agent_clip_in(ev):
    """바둑판에서 온 글을 이 PC 클립보드에 — 그다음 오는 Ctrl+V·우클릭 붙여넣기가 그 글을 붙인다."""
    s_ = str(ev.get("s") or "")
    if IS_SYS[0] or not s_:
        return
    CLIP["last"] = s_                                      # 아래 지켜보기가 이걸 다시 바둑판으로 돌려보내지 않게
    try:
        if clip_get() != s_ and not clip_set(s_):
            log("복사한 글 넣기 실패")
    except Exception as e:
        log("복사한 글 넣기 오류", repr(e)[:120])


def agent_clip_watch(ss, focus):
    """1:1 로 조작받는 동안만 — 이 PC 에서 복사(Ctrl+C·우클릭 복사)하면 그 글을 바둑판으로 보낸다.
    바둑판이 자기 클립보드에 넣고, F7·F8 로 넘긴 옆 PC 에 다시 넣어 줘서 거기서 바로 붙여넣는다 (12-15 사용자)."""
    import ctypes
    seqf = ctypes.windll.user32.GetClipboardSequenceNumber
    seen = seqf()
    while focus["alive"]:
        time.sleep(0.2)
        try:
            n = seqf()
            if n == seen:
                continue
            seen = n
            if IS_SYS[0] or time.time() - CLIP["inp"] > 15:   # 조작 안 받는 중에 바뀐 건 안 보낸다
                continue
            txt = clip_get()
            if txt and txt != CLIP["last"] and len(txt) <= CLIP_MAX:
                CLIP["last"] = txt
                ss(T_CLIP, txt.encode("utf-8"))
        except OSError:
            return
        except Exception:
            pass


def _pyx_load():
    """업데이트·재시작해도 '바쁜 PC' 기억이 남게 파일로 (12-13: 업데이트마다 잊어 열 때 다시 10초 끊김)."""
    try:
        with open(os.path.join(HERE, "moonview_pyx.txt")) as fp:
            return [float(fp.read().strip() or 0)]
    except Exception:
        return [0.0]


PYX_UNTIL = _pyx_load()                                          # 이때까지는 그래픽카드 압축 대신 CPU 압축(리모트티 방식) — 바빠서 그래픽카드 압축이 1초 25장도 못 낸 PC
GDI_W = 1920                                               # 그래픽카드 안 쓰는 보기의 폭 (2560 → 1920 으로 줄여 CPU 압축을 가볍게)
IS_SYS = [False]                                           # 로그인 화면용 수신(SYSTEM)이면 True
_DESK = threading.local()


def input_desk():
    """로그인 화면용 수신만: 이 스레드를 '지금 앞에 보이는 화면'(로그인·잠금·바탕화면)으로 옮긴다 — 리모트티처럼 거기서도 찍고 누르게."""
    if not IS_SYS[0]:
        return
    import ctypes
    u = ctypes.windll.user32
    u.OpenInputDesktop.restype = ctypes.c_void_p
    h = u.OpenInputDesktop(0, False, 0x10000000)
    if not h:
        return
    old = getattr(_DESK, "h", None)
    if u.SetThreadDesktop(ctypes.c_void_p(h)):
        _DESK.h = h
        if old:
            u.CloseDesktop(ctypes.c_void_p(old))
    else:
        u.CloseDesktop(ctypes.c_void_p(h))


class DxGrab:
    """주 모니터를 그래픽카드에서 바로 찍고 그래픽카드에서 줄인다 (DXGI 화면 복제 + 밉맵).
    GDI(StretchBlt)는 찍는 30~70ms 동안 윈도우 화면 갱신을 붙잡아 게임이 툭 멈칫했다 — 이건 붙잡지 않고 CPU 도 거의 안 쓴다 (12-21).
    한 스레드에서만 쓴다. 안 되는 곳(잠금 화면·HDR·회전·옛 그래픽카드)은 예외를 내고, 부르는 쪽이 GDI 로 돌아간다."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes
        self.c, self.w = ctypes, wintypes
        self.dev = self.ctx = self.dup = self.mip = self.srv = None
        self.stage = {}                                    # 밉 단계 → 읽기용 작은 판
        self.last = {}                                     # 밉 단계 → 마지막 그림 (화면이 안 바뀌면 그대로 씀)
        self.W = self.H = 0
        self.fails = 0
        self._open()

    # ── COM 부르기 도우미 ──
    def _call(self, obj, idx, restype, *args):
        c = self.c
        vt = c.cast(c.cast(obj, c.POINTER(c.c_void_p))[0], c.POINTER(c.c_void_p))
        at = [type(a) if isinstance(a, (c.c_uint, c.c_long, c.c_ulong, c.c_int)) else c.c_void_p for a in args]
        return c.WINFUNCTYPE(restype, c.c_void_p, *at)(vt[idx])(obj, *args)

    def _hr(self, obj, idx, *args):
        hr = self._call(obj, idx, self.c.c_long, *args)
        if hr < 0:
            raise OSError("DXGI 0x%08X (%d)" % (hr & 0xFFFFFFFF, idx))
        return hr

    def _rel(self, obj):
        if obj:
            try:
                self._call(obj, 2, self.c.c_ulong)
            except Exception:
                pass

    def _guid(self, s):
        import uuid
        return (self.c.c_byte * 16).from_buffer_copy(uuid.UUID(s).bytes_le)

    def _qi(self, obj, iid):
        p = self.c.c_void_p()
        self._hr(obj, 0, self.c.byref(self._guid(iid)), self.c.byref(p))
        return p

    def _open(self):
        c, w = self.c, self.w
        dxgi, d3d = c.WinDLL("dxgi"), c.WinDLL("d3d11")
        fac = c.c_void_p()
        hr = dxgi.CreateDXGIFactory1(c.byref(self._guid("770aae78-f26f-4dba-a829-253c83d1b387")), c.byref(fac))
        if hr < 0:
            raise OSError("CreateDXGIFactory1 0x%08X" % (hr & 0xFFFFFFFF))

        class ODESC(c.Structure):
            _fields_ = [("name", c.c_wchar * 32), ("l", c.c_long), ("t", c.c_long), ("r", c.c_long), ("b", c.c_long),
                        ("att", w.BOOL), ("rot", c.c_uint), ("mon", c.c_void_p)]
        ad = out = None
        try:
            i = 0
            while out is None:                             # 주 모니터(왼쪽 위가 0,0)를 가진 그래픽카드·출력 찾기
                a = c.c_void_p()
                if self._call(fac, 12, c.c_long, c.c_uint(i), c.byref(a)) < 0:
                    break
                j = 0
                while True:
                    o = c.c_void_p()
                    if self._call(a, 7, c.c_long, c.c_uint(j), c.byref(o)) < 0:
                        break
                    d = ODESC()
                    self._hr(o, 7, c.byref(d))
                    if d.att and d.l == 0 and d.t == 0:
                        if d.rot not in (0, 1):
                            self._rel(o)
                            raise OSError("화면이 돌아가 있음")
                        ad, out = a, o
                        break
                    self._rel(o)
                    j += 1
                if out is None:
                    self._rel(a)
                i += 1
        finally:
            self._rel(fac)
        if out is None:
            raise OSError("주 모니터를 못 찾음")
        try:
            dev, ctx, fl = c.c_void_p(), c.c_void_p(), c.c_uint()
            hr = d3d.D3D11CreateDevice(ad, 0, None, 0x20, None, 0, 7, c.byref(dev), c.byref(fl), c.byref(ctx))   # UNKNOWN 종류(그래픽카드 지정) · BGRA
            if hr < 0:
                raise OSError("D3D11CreateDevice 0x%08X" % (hr & 0xFFFFFFFF))
            self.dev, self.ctx = dev, ctx
            o1 = self._qi(out, "00cddea8-939b-4b83-a340-a685226666cc")
            try:
                dup = c.c_void_p()
                self._hr(o1, 22, dev, c.byref(dup))
                self.dup = dup
            finally:
                self._rel(o1)
        finally:
            self._rel(out)
            self._rel(ad)

        class DDESC(c.Structure):
            _fields_ = [("w", c.c_uint), ("h", c.c_uint), ("rn", c.c_uint), ("rd", c.c_uint), ("fmt", c.c_uint),
                        ("so", c.c_uint), ("sc", c.c_uint), ("rot", c.c_uint), ("sysmem", w.BOOL)]
        dd = DDESC()
        self._call(self.dup, 7, None, c.byref(dd))
        if dd.fmt != 87:                                   # B8G8R8A8 만 (HDR 화면은 GDI 로)
            raise OSError("화면 형식 %d" % dd.fmt)
        self.W, self.H = dd.w, dd.h
        self._tex()

    def _tex(self):
        c = self.c

        class TDESC(c.Structure):
            _fields_ = [("w", c.c_uint), ("h", c.c_uint), ("mips", c.c_uint), ("arr", c.c_uint), ("fmt", c.c_uint),
                        ("sc", c.c_uint), ("sq", c.c_uint), ("use", c.c_uint), ("bind", c.c_uint), ("cpu", c.c_uint), ("misc", c.c_uint)]
        self.TDESC = TDESC
        n = 1
        while (self.W >> n) >= 160 and (self.H >> n) >= 90 and n < 6:
            n += 1
        self.levels = n
        t = TDESC(self.W, self.H, n, 1, 87, 1, 0, 0, 0x20 | 0x8, 0, 0x1)   # 기본 · 그리기+읽기 · 밉 만들기
        mip = c.c_void_p()
        self._hr(self.dev, 5, c.byref(t), None, c.byref(mip))
        self.mip = mip
        srv = c.c_void_p()
        self._hr(self.dev, 7, mip, None, c.byref(srv))
        self.srv = srv

    def level_for(self, tw):
        lv = 0
        while lv + 1 < self.levels and (self.W >> (lv + 1)) >= tw:
            lv += 1
        return lv

    def grab(self, tw):
        """폭 tw 로 줄인 PIL 그림. 화면이 안 바뀌었으면 마지막 그림."""
        c = self.c
        from PIL import Image
        lv = self.level_for(int(tw))
        info = (c.c_byte * 64)()
        res = c.c_void_p()
        hr = self._call(self.dup, 8, c.c_long, c.c_uint(0 if lv in self.last else 200), c.byref(info), c.byref(res))
        if hr == -2005270489:                              # DXGI_ERROR_WAIT_TIMEOUT — 바뀐 게 없음
            if lv in self.last:
                return self.last[lv]
            raise OSError("첫 장을 못 받음")
        if hr < 0:
            raise OSError("AcquireNextFrame 0x%08X" % (hr & 0xFFFFFFFF))   # 잠금 화면·화면 모드 바뀜 등 — 새로 열어야 함
        if int.from_bytes(bytes(info)[:8], "little", signed=True) == 0:   # LastPresentTime 0 = 새로 그려진 화면이 없음 (마우스만 움직임·막 연 첫 장)
            self._rel(res)                                 # 막 연 첫 장은 아직 안 그려진 검은 그림 — 칸이 검게 됐다 돌아오던 원인 (12-21 2.16)
            self._call(self.dup, 14, c.c_long)
            if lv in self.last:
                return self.last[lv]
            img = grab_scaled(int(tw))                     # 첫 장은 예전 방식으로 채우고, 화면이 바뀌면 그때부터 DXGI 그림
            self.last = {lv: img}
            return img
        try:
            tex = self._qi(res, "6f15aaf2-d208-4e89-9ab4-489535d34f9c")
            try:
                self._call(self.ctx, 46, None, self.mip, c.c_uint(0), c.c_uint(0), c.c_uint(0), c.c_uint(0), tex, c.c_uint(0), None)
            finally:
                self._rel(tex)
        finally:
            self._rel(res)
            self._call(self.dup, 14, c.c_long)
        self._call(self.ctx, 54, None, self.srv)           # 그래픽카드에서 반씩 줄인 단계들 만들기
        lw, lh = max(1, self.W >> lv), max(1, self.H >> lv)
        st = self.stage.get(lv)
        if st is None:
            t = self.TDESC(lw, lh, 1, 1, 87, 1, 0, 3, 0, 0x20000, 0)       # 읽기 전용(STAGING)
            st = c.c_void_p()
            self._hr(self.dev, 5, c.byref(t), None, c.byref(st))
            self.stage[lv] = st
        self._call(self.ctx, 46, None, st, c.c_uint(0), c.c_uint(0), c.c_uint(0), c.c_uint(0), self.mip, c.c_uint(lv), None)

        class MAP(c.Structure):
            _fields_ = [("p", c.c_void_p), ("rp", c.c_uint), ("dp", c.c_uint)]
        m = MAP()
        self._hr(self.ctx, 14, st, c.c_uint(0), c.c_uint(1), c.c_uint(0), c.byref(m))
        try:
            data = c.string_at(m.p, m.rp * lh)
        finally:
            self._call(self.ctx, 15, None, st, c.c_uint(0))
        img = Image.frombuffer("RGB", (lw, lh), data, "raw", "BGRX", m.rp, 1)
        if lw != tw:
            img = img.resize((int(tw), max(1, lh * int(tw) // lw)), Image.BILINEAR)
        else:
            img = img.copy()
        self.last = {lv: img}
        return img

    def close(self):
        for o in list(self.stage.values()) + [self.srv, self.mip, self.dup, self.ctx, self.dev]:
            self._rel(o)
        self.stage, self.srv, self.mip, self.dup, self.ctx, self.dev = {}, None, None, None, None, None


_DX = {"g": None, "next": 0.0, "why": "", "hold": 0.0, "lock": __import__("threading").Lock()}


def dx_release(sec=5.0):
    """큰 창 찍기(PyAV ddagrab)가 열리기 전에 칸 그림용 DXGI 를 내려놓는다 — 한 프로그램에 DXGI 복제는 하나뿐이라
    칸 그림이 쥐고 있으면 큰 창 찍기가 'Invalid argument' 로 3초마다 실패·재시작해 1:1 창이 깜빡이고 1초 7장으로 멈칫거렸다 (12-21 2.13 no14)."""
    _DX["hold"] = time.time() + sec
    with _DX["lock"]:
        g = _DX["g"]
        _DX["g"] = None
        if g is not None:
            try:
                g.close()
            except Exception:
                pass


class _DxYield(Exception):
    pass


def grab_thumb(tw, use_dx=True):
    """바둑판 칸 그림 — 그래픽카드(DXGI)로 찍고 줄임: 화면 갱신을 안 붙잡아 게임이 안 멈칫하고 CPU 도 1/5 (12-21 실측:
    4K 에서 GDI 65ms·화면 멈춤 최대 56ms → DXGI 6.5ms·멈춤 없음). 안 되면(잠금 화면·HDR 등) 예전 GDI, 15초 뒤 다시 해 본다.
    한 프로그램에 DXGI 복제는 하나만 되므로 칸 그림에만 쓴다 (큰 창 첫 화면은 GDI 그대로)."""
    now = time.time()
    if use_dx and not VID_DDA[0] and now >= _DX["hold"] and now >= _DX["next"]:   # 큰 창 찍기가 열려 있으면 그쪽에 양보 (GDI)
        try:
            with _DX["lock"]:
                if VID_DDA[0] or time.time() < _DX["hold"]:
                    raise _DxYield()
                if _DX["g"] is None:
                    _DX["g"] = DxGrab()
                    log("칸 그림 찍기: 그래픽카드(DXGI)", "%dx%d" % (_DX["g"].W, _DX["g"].H))
                return _DX["g"].grab(tw)
        except _DxYield:
            pass
        except Exception as e:
            try:
                if _DX["g"] is not None:
                    _DX["g"].close()
            except Exception:
                pass
            _DX["g"], _DX["next"] = None, time.time() + 15
            if repr(e) != _DX["why"]:
                _DX["why"] = repr(e)
                log("칸 그림 DXGI 안 됨 → 예전 방식(GDI)", repr(e)[:160])
    return grab_scaled(tw)


def grab_scaled(tw, src=None):
    """주 모니터를 찍으면서 바로 폭 tw 로 곱게 줄인다 (HALFTONE). 윈도우 함수가 직접 하므로
    그동안 파이썬이 쉬지 않고 압축·전송을 동시에 할 수 있다 — 크게 보기 초당 장수를 올리려고."""
    input_desk()
    import ctypes
    from ctypes import wintypes
    from PIL import Image
    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    vp = ctypes.c_void_p
    u.GetDC.restype, u.GetDC.argtypes = vp, [vp]
    u.ReleaseDC.argtypes = [vp, vp]
    g.CreateCompatibleDC.restype, g.CreateCompatibleDC.argtypes = vp, [vp]
    g.CreateDIBSection.restype = vp
    g.CreateDIBSection.argtypes = [vp, vp, wintypes.UINT, ctypes.POINTER(vp), vp, wintypes.DWORD]
    g.SelectObject.restype, g.SelectObject.argtypes = vp, [vp, vp]
    g.DeleteObject.argtypes, g.DeleteDC.argtypes = [vp], [vp]
    g.SetStretchBltMode.argtypes = [vp, ctypes.c_int]
    g.SetBrushOrgEx.argtypes = [vp, ctypes.c_int, ctypes.c_int, vp]
    g.StretchBlt.argtypes = [vp] + [ctypes.c_int] * 4 + [vp] + [ctypes.c_int] * 4 + [wintypes.DWORD]

    class BIH(ctypes.Structure):
        _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                    ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                    ("biSizeImage", wintypes.DWORD), ("x", ctypes.c_long), ("y", ctypes.c_long),
                    ("used", wintypes.DWORD), ("imp", wintypes.DWORD)]

    W, H = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
    sx, sy, sw, sh = src or (0, 0, W, H)                   # src = 클라 하나 자리 (없으면 화면 전체)
    tw = max(16, min(int(tw), sw))
    th = max(1, sh * tw // sw)
    sdc = u.GetDC(None)
    mdc = g.CreateCompatibleDC(sdc)
    bi = BIH(ctypes.sizeof(BIH), tw, -th, 1, 32, 0, 0, 0, 0, 0, 0)
    bits = vp()
    bmp = g.CreateDIBSection(mdc, ctypes.byref(bi), 0, ctypes.byref(bits), None, 0)
    old = g.SelectObject(mdc, bmp)
    try:
        g.SetStretchBltMode(mdc, 4)                        # HALFTONE — 글자가 깨지지 않게 곱게 줄이기
        g.SetBrushOrgEx(mdc, 0, 0, None)
        if not g.StretchBlt(mdc, 0, 0, tw, th, sdc, sx, sy, sw, sh, 0x00CC0020):
            raise OSError("화면을 못 찍음")
        data = ctypes.string_at(bits, tw * th * 4)
    finally:
        g.SelectObject(mdc, old)
        g.DeleteObject(bmp)
        g.DeleteDC(mdc)
        u.ReleaseDC(None, sdc)
    return Image.frombuffer("RGB", (tw, th), data, "raw", "BGRX", 0, 1)


def agent_grabber(focus, shots):
    """크게 보는 동안 화면을 쉬지 않고 찍어 둔다 — 압축·전송과 동시에 돌아서 초당 장수가 올라간다."""
    import ctypes
    try:                                                   # 화면 배율(150% 등)과 상관없이 진짜 픽셀로 찍게
        ctypes.windll.user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        pass
    hwnd = None                                            # (예전엔 이 줄을 '높음'으로 돌렸는데 고화질로 넘어가는 동안 게임을 눌러 멈칫 — 보통으로)
    while focus["alive"]:
        if not focus["w"]:
            hwnd, focus["rect"] = None, None
            time.sleep(0.1)
            continue
        t0 = time.time()
        src = None
        if focus.get("crop"):                              # 클라 하나만 — 처음엔 마우스 밑의 창을 고르고 그 창을 따라간다
            try:
                hwnd, src = client_rect_under_cursor(hwnd)
            except Exception:
                hwnd, src = None, None
            if src:
                W, H = ctypes.windll.user32.GetSystemMetrics(0), ctypes.windll.user32.GetSystemMetrics(1)
                focus["rect"] = (src[0] / W, src[1] / H, src[2] / W, src[3] / H)
            else:
                focus["rect"] = None
        else:
            hwnd, focus["rect"] = None, None
        try:
            img = grab_scaled(focus["w"], src)
            time.sleep(max(0.0, 1 / (40 if src else 30) - (time.time() - t0)))   # 온 화면은 1초에 30장까지 — 쉬지 않고 찍으면 게임 PC 를 눌러 멈칫
        except Exception:
            time.sleep(0.2)                                # 잠금 화면 등
            continue
        with shots["cv"]:
            shots["img"], shots["t"] = img, time.time()
            shots["cv"].notify_all()


def cursor_shape(cache):
    """그 PC 의 지금 마우스 모양 — 바뀌었으면 .cur 파일 내용(숨김이면 b""), 그대로면 None.
    큰 창에서도 Moonlight 와 같은 마우스 모양이 보이게 (바뀔 때 '원래 화살표'로 튀지 않게)."""
    input_desk()
    import ctypes
    from ctypes import wintypes
    u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")      # 따로 불러 다른 곳의 argtypes 와 안 섞이게
    vp = ctypes.c_void_p

    class CI(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD), ("hCursor", vp), ("pt", wintypes.POINT)]

    class II(ctypes.Structure):
        _fields_ = [("fIcon", wintypes.BOOL), ("xHot", wintypes.DWORD), ("yHot", wintypes.DWORD),
                    ("hbmMask", vp), ("hbmColor", vp)]

    class BM(ctypes.Structure):
        _fields_ = [("bmType", ctypes.c_long), ("bmWidth", ctypes.c_long), ("bmHeight", ctypes.c_long),
                    ("bmWidthBytes", ctypes.c_long), ("bmPlanes", wintypes.WORD), ("bmBitsPixel", wintypes.WORD),
                    ("bmBits", vp)]

    class BIH(ctypes.Structure):
        _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                    ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                    ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", ctypes.c_long),
                    ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]

    u.GetIconInfo.argtypes = [vp, vp]
    u.DrawIconEx.argtypes = [vp, ctypes.c_int, ctypes.c_int, vp, ctypes.c_int, ctypes.c_int, wintypes.UINT, vp, wintypes.UINT]
    g.GetObjectW.argtypes = [vp, ctypes.c_int, vp]
    g.DeleteObject.argtypes = [vp]
    g.CreateCompatibleDC.restype, g.CreateCompatibleDC.argtypes = vp, [vp]
    g.CreateDIBSection.restype, g.CreateDIBSection.argtypes = vp, [vp, vp, wintypes.UINT, vp, vp, wintypes.DWORD]
    g.SelectObject.restype, g.SelectObject.argtypes = vp, [vp, vp]
    g.DeleteDC.argtypes = [vp]
    ci = CI()
    ci.cbSize = ctypes.sizeof(CI)
    if not u.GetCursorInfo(ctypes.byref(ci)):
        return None
    key = (ci.hCursor or 0) if ci.flags & 1 else 0
    if key == cache.get("k"):
        return None
    cache["k"] = key
    if not key:
        return b""
    ii = II()
    if not u.GetIconInfo(ci.hCursor, ctypes.byref(ii)):
        return None
    try:
        bm = BM()
        g.GetObjectW(ii.hbmColor or ii.hbmMask, ctypes.sizeof(BM), ctypes.byref(bm))
        w, h = bm.bmWidth, bm.bmHeight if ii.hbmColor else bm.bmHeight // 2
        hx, hy = ii.xHot, ii.yHot
    finally:
        for b in (ii.hbmMask, ii.hbmColor):
            if b:
                g.DeleteObject(b)
    if not (0 < w <= 256 and 0 < h <= 256):
        return None

    def render(bg):
        dc = g.CreateCompatibleDC(None)
        bi = BIH(40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        bits = vp()
        bmp = g.CreateDIBSection(dc, ctypes.byref(bi), 0, ctypes.byref(bits), None, 0)
        old = g.SelectObject(dc, bmp)
        try:
            ctypes.memset(bits, bg, w * h * 4)
            u.DrawIconEx(dc, 0, 0, ci.hCursor, w, h, 0, None, 3)     # DI_NORMAL
            return ctypes.string_at(bits, w * h * 4)
        finally:
            g.SelectObject(dc, old)
            g.DeleteObject(bmp)
            g.DeleteDC(dc)

    blk, wht = render(0), render(255)
    xor, mask = bytearray(), bytearray()
    row = ((w + 31) // 32) * 4
    for y in range(h - 1, -1, -1):                         # .cur 는 아래 줄부터
        mrow = bytearray(row)
        for x in range(w):
            i = (y * w + x) * 4
            a = 255 - min(255, max(0, (wht[i] - blk[i] + wht[i + 1] - blk[i + 1] + wht[i + 2] - blk[i + 2]) // 3))
            if a:
                xor += bytes((min(255, blk[i] * 255 // a), min(255, blk[i + 1] * 255 // a),
                              min(255, blk[i + 2] * 255 // a), a))
            else:
                xor += b"\0\0\0\0"
                mrow[x // 8] |= 0x80 >> (x % 8)
        mask += mrow
    img = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0, len(xor) + len(mask), 0, 0, 0, 0) + bytes(xor) + bytes(mask)
    return struct.pack("<HHH", 0, 2, 1) + struct.pack("<BBBBHHII", w % 256, h % 256, 0, 0, hx, hy, len(img), 22) + img


def file_pack(hdr, data=b""):
    h = json.dumps(hdr, ensure_ascii=False).encode("utf-8")
    return struct.pack(">I", len(h)) + h + data


def file_unpack(body):
    (n,) = struct.unpack(">I", body[:4])
    return json.loads(body[4:4 + n].decode("utf-8")), body[4 + n:]


def sys_cursor_restore():
    """바둑판이 바꿔 둔 마우스 화살표를 윈도우 원래 설정으로 되돌린다."""
    try:
        import ctypes
        ctypes.windll.user32.SystemParametersInfoW(0x57, 0, None, 0)   # SPI_SETCURSORS
    except Exception:
        pass


def desktop_dir():
    import ctypes
    buf = ctypes.create_unicode_buffer(520)
    try:
        if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf) == 0 and buf.value:   # 바탕 화면
            return buf.value
    except Exception:
        pass
    return os.path.join(os.path.expanduser("~"), "Desktop")


def file_op(hdr, data=b""):
    """파일 일 하나 (이 PC 에서) — 수신 PC 도, 바둑판의 '로컬 장치' 쪽도 같은 것을 쓴다.
    list(폴더 목록) · walk(폴더 안 파일 전부) · get(읽기 한 토막) · put(쓰기 한 토막) · mkdir."""
    op, path = hdr.get("op"), str(hdr.get("path") or "")
    try:
        if op == "list":
            if path == "::drives":                         # 내 PC — 드라이브들
                import string
                items = [[d + ":\\", True, 0, 0] for d in string.ascii_uppercase if os.path.exists(d + ":\\")]
                return {"path": path, "items": items}, b""
            path = os.path.abspath(path or desktop_dir())
            items = []
            with os.scandir(path) as it:
                for e in it:
                    try:
                        isd = e.is_dir()
                        stt = e.stat()
                        items.append([e.name, isd, 0 if isd else stt.st_size, int(stt.st_mtime)])
                    except OSError:
                        items.append([e.name, False, 0, 0])
            return {"path": path, "items": items, "home": desktop_dir()}, b""
        if op == "walk":
            files = []
            for root_, dirs, fs in os.walk(path):
                for f in fs:
                    fp = os.path.join(root_, f)
                    try:
                        files.append([os.path.relpath(fp, path), os.path.getsize(fp)])
                    except OSError:
                        pass
                if len(files) > 50000:
                    break
            return {"files": files}, b""
        if op == "get":
            off, n = int(hdr.get("off") or 0), max(1, min(FILE_CHUNK, int(hdr.get("n") or FILE_CHUNK)))
            with open(path, "rb") as fp:
                fp.seek(off)
                chunk = fp.read(n)
            return {"size": os.path.getsize(path), "mtime": int(os.path.getmtime(path))}, chunk
        if op == "put":                                    # 임시 파일에 다 쓴 뒤 마지막에 바꿔 넣는다 — 도중에 원본이 잘리지 않게
            off, tmp = int(hdr.get("off") or 0), path + ".moonpart"
            if off == 0:
                os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
                fp = open(tmp, "wb")
            else:
                fp = open(tmp, "r+b")
                fp.seek(off)
            with fp:
                fp.write(data)
            if hdr.get("last"):
                if hdr.get("mtime"):
                    os.utime(tmp, (int(hdr["mtime"]), int(hdr["mtime"])))
                os.replace(tmp, path)
            return {"ok": 1}, b""
        if op == "drop":                                   # 취소·실패 — 쓰다 만 임시 파일 지우기
            try:
                os.remove(path + ".moonpart")
            except OSError:
                pass
            return {"ok": 1}, b""
        if op == "mkdir":
            os.makedirs(path, exist_ok=True)
            return {"ok": 1}, b""
        return {"err": "모르는 일: %s" % op}, b""
    except Exception as e:
        why = {FileNotFoundError: "파일이나 폴더가 없습니다", PermissionError: "권한이 없거나 다른 프로그램이 쓰고 있습니다",
               FileExistsError: "같은 이름이 이미 있습니다", NotADirectoryError: "폴더가 아닙니다",
               IsADirectoryError: "폴더라서 열 수 없습니다"}.get(type(e))
        return {"err": "%s — %s" % (why or "못 했습니다 (%s)" % type(e).__name__, path)}, b""


def agent_files(s, focus, slk, fq):
    """파일 일은 따로 — 큰 파일을 읽고 쓰는 동안에도 마우스·키 조작이 밀리지 않게."""
    import queue
    while focus["alive"]:
        try:
            body = fq.get(timeout=2)
        except queue.Empty:
            continue
        try:
            hdr, data = file_unpack(body)
            out, od = file_op(hdr, data)
            out["rid"], out["v"] = hdr.get("rid"), hdr.get("v")
            with slk:
                send_msg(s, T_FILE, file_pack(out, od))
        except OSError:
            break
        except Exception as e:
            log("파일 일 실패", repr(e))


def gpu_mem():
    import ctypes
    from ctypes import wintypes
    """그래픽카드 메모리: 전용(진짜 그래픽 메모리) 사용 · 공유(넘쳐서 컴퓨터 램을 빌려 쓴 것) 사용 — MB, 어댑터 중 가장 큰 것."""
    pdh = ctypes.WinDLL("pdh")
    q = ctypes.c_void_p()
    if pdh.PdhOpenQueryW(None, None, ctypes.byref(q)):
        return None
    try:
        cs = {}
        for k, path in (("ded", r"\GPU Adapter Memory(*)\Dedicated Usage"), ("shr", r"\GPU Adapter Memory(*)\Shared Usage")):
            c = ctypes.c_void_p()
            if pdh.PdhAddEnglishCounterW(q, path, None, ctypes.byref(c)) == 0:
                cs[k] = c
        if pdh.PdhCollectQueryData(q):
            return None
        out = {}
        class FCV(ctypes.Structure):
            _fields_ = [("CStatus", wintypes.DWORD), ("pad", wintypes.DWORD), ("largeValue", ctypes.c_longlong)]
        class ITEM(ctypes.Structure):
            _fields_ = [("szName", ctypes.c_wchar_p), ("FmtValue", FCV)]
        for k, c in cs.items():
            size, cnt = wintypes.DWORD(0), wintypes.DWORD(0)
            pdh.PdhGetFormattedCounterArrayW(c, 0x400, ctypes.byref(size), ctypes.byref(cnt), None)   # PDH_FMT_LARGE
            buf = ctypes.create_string_buffer(size.value)
            if pdh.PdhGetFormattedCounterArrayW(c, 0x400, ctypes.byref(size), ctypes.byref(cnt), buf):
                continue
            items = ctypes.cast(buf, ctypes.POINTER(ITEM))
            out[k] = max((items[i].FmtValue.largeValue for i in range(cnt.value)), default=0) // (1 << 20)
        return out
    finally:
        pdh.PdhCloseQuery(q)


def gpu_proc_mem(n=6):
    """프로그램별 그래픽 메모리 (전용+공유, MB) — 누가 그래픽 메모리를 먹는지."""
    import ctypes, re
    from ctypes import wintypes
    pdh = ctypes.WinDLL("pdh")
    q = ctypes.c_void_p()
    if pdh.PdhOpenQueryW(None, None, ctypes.byref(q)):
        return []
    try:
        cs = []
        for path in (r"\GPU Process Memory(*)\Dedicated Usage", r"\GPU Process Memory(*)\Shared Usage"):
            c = ctypes.c_void_p()
            if pdh.PdhAddEnglishCounterW(q, path, None, ctypes.byref(c)) == 0:
                cs.append(c)
        if pdh.PdhCollectQueryData(q):
            return []
        class FCV(ctypes.Structure):
            _fields_ = [("CStatus", wintypes.DWORD), ("pad", wintypes.DWORD), ("largeValue", ctypes.c_longlong)]
        class ITEM(ctypes.Structure):
            _fields_ = [("szName", ctypes.c_wchar_p), ("FmtValue", FCV)]
        per = {}
        for c in cs:
            size, cnt = wintypes.DWORD(0), wintypes.DWORD(0)
            pdh.PdhGetFormattedCounterArrayW(c, 0x400, ctypes.byref(size), ctypes.byref(cnt), None)
            buf = ctypes.create_string_buffer(size.value)
            if pdh.PdhGetFormattedCounterArrayW(c, 0x400, ctypes.byref(size), ctypes.byref(cnt), buf):
                continue
            it = ctypes.cast(buf, ctypes.POINTER(ITEM))
            for i in range(cnt.value):
                mm = re.match(r"pid_(\d+)_", it[i].szName or "")
                if mm:
                    per[int(mm.group(1))] = per.get(int(mm.group(1)), 0) + it[i].FmtValue.largeValue
        k = ctypes.windll.kernel32
        k.OpenProcess.restype = ctypes.c_void_p
        by = {}
        for pid, v in per.items():
            name = str(pid)
            h = k.OpenProcess(0x1000, False, pid)
            if h:
                b, sz = ctypes.create_unicode_buffer(520), wintypes.DWORD(520)
                if k.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, b, ctypes.byref(sz)):
                    name = os.path.basename(b.value)
                k.CloseHandle(ctypes.c_void_p(h))
            a = by.setdefault(name, [0, 0])
            a[0] += v; a[1] += 1
        top = sorted(by.items(), key=lambda x: -x[1][0])[:n]
        return ["%s%s %dMB" % (nm, "×%d" % c if c > 1 else "", v >> 20) for nm, (v, c) in top if v >> 20 >= 30]
    finally:
        pdh.PdhCloseQuery(q)


def gpu_stats():
    """그래픽카드 사용률·메모리·화면 압축 지연 (NVIDIA 만) — 고화질이 멈칫할 때 게임 PC 가 꽉 찼는지 보려고."""
    import subprocess
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total,"
                            "encoder.stats.averageFps,encoder.stats.averageLatency", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=3, creationflags=0x08000000)
        v = [x.strip() for x in r.stdout.splitlines()[0].split(",")]
        return {"gpu": int(v[0]), "vram": int(v[1]), "vram_t": int(v[2]), "enc_fps": int(v[3]), "enc_us": int(v[4])}
    except Exception:
        return {}


def top_procs(prev, n=4):
    """CPU 를 많이 쓰는 프로그램 (이름별 합, 전체 CPU 대비 %) — 고화질이 멈칫할 때 게임 PC 에서 누가 CPU 를 먹는지."""
    import ctypes, os
    from ctypes import wintypes
    k, ps = ctypes.windll.kernel32, ctypes.windll.psapi
    arr = (wintypes.DWORD * 4096)()
    got = wintypes.DWORD()
    if not ps.EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(got)):
        return []
    k.OpenProcess.restype = ctypes.c_void_p
    now, cur, use = time.time(), {}, {}
    old, old_t = prev.get("pt") or {}, prev.get("pt_t")
    for pid in arr[:got.value // 4]:
        h = k.OpenProcess(0x1000, False, pid)              # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            continue
        try:
            ft = [wintypes.FILETIME() for _ in range(4)]
            if not k.GetProcessTimes(ctypes.c_void_p(h), *(ctypes.byref(f) for f in ft)):
                continue
            t = sum((f.dwHighDateTime << 32) | f.dwLowDateTime for f in ft[2:])
            name = old.get(pid, (0, None))[1]
            if not name:
                buf, sz = ctypes.create_unicode_buffer(520), wintypes.DWORD(520)
                k.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, buf, ctypes.byref(sz))
                name = os.path.basename(buf.value) or str(pid)
            cur[pid] = (t, name)
            if pid in old and old_t:
                use[name] = use.get(name, 0) + max(0, t - old[pid][0])
        finally:
            k.CloseHandle(ctypes.c_void_p(h))
    prev["pt"], prev["pt_t"] = cur, now
    if not old_t:
        return []
    whole = (now - old_t) * 1e7 * (os.cpu_count() or 1)   # 100ns 단위 · 모든 코어
    top = sorted(use.items(), key=lambda x: -x[1])[:n]
    return ["%s %d%%" % (nm, round(100 * v / whole)) for nm, v in top if whole > 0 and v / whole >= 0.01]


def hw_names(prev):
    """CPU·그래픽카드 이름과 그래픽 메모리 크기 (한 번만 읽음) — [메인 리스트] 용."""
    if "hw" in prev:
        return prev["hw"]
    import re, winreg
    hw = {}
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as kk:
            nm = winreg.QueryValueEx(kk, "ProcessorNameString")[0]
        nm = re.sub(r"\(R\)|\(TM\)|\bCPU\b|@.*$|\d+(th|st|nd|rd) Gen|Processor|\d+-Core|Intel|AMD|Core", " ", nm)
        hw["cpu_nm"] = " ".join(nm.split())
    except Exception:
        pass
    try:                                                   # 켜지기만 하면 붙나 — 관리자로 도나 · 자동 로그인 (12-13)
        import ctypes
        hw["adm"] = bool(ctypes.windll.shell32.IsUserAnAdmin())
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon") as kk:
            hw["alog"] = str(winreg.QueryValueEx(kk, "AutoAdminLogon")[0]) == "1"
    except Exception:
        hw.setdefault("alog", False)
    try:                                                   # 메인보드 (12-12 사용자 요청)
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\BIOS") as kk:
            mk = winreg.QueryValueEx(kk, "BaseBoardManufacturer")[0].strip()
            pr = winreg.QueryValueEx(kk, "BaseBoardProduct")[0].strip()
        low = mk.lower()
        mk = next((v for k, v in (("asus", "ASUS"), ("micro-star", "MSI"), ("msi", "MSI"), ("gigabyte", "GIGABYTE"),
                                  ("asrock", "ASRock"), ("biostar", "BIOSTAR")) if k in low), mk.split(" ")[0])
        hw["mb_nm"] = (mk + " " + pr).strip() if mk.lower() not in pr.lower() else pr
    except Exception:
        pass
    live = set()                                           # 지금 꽂혀 화면에 붙은 카드만 (예전 카드 기록이 남아 있음)
    try:
        import ctypes
        from ctypes import wintypes

        class DD(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("DeviceName", wintypes.WCHAR * 32), ("DeviceString", wintypes.WCHAR * 128),
                        ("StateFlags", wintypes.DWORD), ("DeviceID", wintypes.WCHAR * 128), ("DeviceKey", wintypes.WCHAR * 128)]
        for i in range(16):
            dd = DD()
            dd.cb = ctypes.sizeof(DD)
            if not ctypes.windll.user32.EnumDisplayDevicesW(None, i, ctypes.byref(dd), 0):
                break
            if dd.StateFlags & 1:                          # DISPLAY_DEVICE_ATTACHED_TO_DESKTOP
                live.add(dd.DeviceString.strip())
    except Exception:
        pass
    try:
        best = (0, "")
        cls = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, cls) as root:
            for i in range(32):
                try:
                    sub = winreg.EnumKey(root, i)
                except OSError:
                    break
                try:
                    with winreg.OpenKey(root, sub) as kk:
                        desc = winreg.QueryValueEx(kk, "DriverDesc")[0]
                        try:
                            mem = int(winreg.QueryValueEx(kk, "HardwareInformation.qwMemorySize")[0])
                        except OSError:
                            v = winreg.QueryValueEx(kk, "HardwareInformation.MemorySize")[0]
                            mem = int.from_bytes(v[:4], "little") if isinstance(v, bytes) else int(v)
                    if (not live or desc.strip() in live) and mem > best[0]:
                        best = (mem, desc)
                except OSError:
                    continue
        if best[1]:
            hw["gpu_nm"] = " ".join(re.sub(r"NVIDIA|GeForce|AMD|Radeon\(TM\)|\(R\)", " ", best[1]).split())
            hw["g_tot"] = round(best[0] / 1024 ** 3)
    except Exception:
        pass
    prev["hw"] = hw
    return hw


def gpu_pdh(prev):
    """그래픽카드 사용률(작업 관리자와 같은 방식)·사용 중 메모리 — 윈도우 성능 카운터라 프로그램을 띄우지 않는다 (nvidia-smi 는 게임 멈칫 우려)."""
    import ctypes
    from ctypes import wintypes
    pdh = ctypes.windll.pdh
    q = prev.get("pdh")
    if q is None:
        qh, c1, c2 = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
        if pdh.PdhOpenQueryW(None, None, ctypes.byref(qh)) != 0:
            prev["pdh"] = False
            return {}
        if pdh.PdhAddEnglishCounterW(qh, r"\GPU Engine(*)\Utilization Percentage", None, ctypes.byref(c1)) != 0 or \
                pdh.PdhAddEnglishCounterW(qh, r"\GPU Adapter Memory(*)\Dedicated Usage", None, ctypes.byref(c2)) != 0:
            pdh.PdhCloseQuery(qh)
            prev["pdh"] = False
            return {}
        pdh.PdhCollectQueryData(qh)                        # 사용률은 두 번 재야 나온다 — 첫 번은 바탕
        prev["pdh"] = (qh, c1, c2)
        return {}
    if not q:
        return {}
    qh, c1, c2 = q
    if pdh.PdhCollectQueryData(qh) != 0:
        return {}

    class VAL(ctypes.Structure):
        _fields_ = [("CStatus", wintypes.DWORD), ("doubleValue", ctypes.c_double)]

    class ITEM(ctypes.Structure):
        _fields_ = [("szName", ctypes.c_wchar_p), ("FmtValue", VAL)]

    def items(c):
        size, n = wintypes.DWORD(0), wintypes.DWORD(0)
        pdh.PdhGetFormattedCounterArrayW(c, 0x00000200 | 0x00008000, ctypes.byref(size), ctypes.byref(n), None)   # DOUBLE | NOCAP100
        if not size.value:
            return []
        buf = ctypes.create_string_buffer(size.value)
        if pdh.PdhGetFormattedCounterArrayW(c, 0x00000200 | 0x00008000, ctypes.byref(size), ctypes.byref(n), buf) != 0:
            return []
        arr = ctypes.cast(buf, ctypes.POINTER(ITEM))
        return [(arr[i].szName or "", arr[i].FmtValue.doubleValue) for i in range(n.value) if arr[i].FmtValue.CStatus in (0, 1)]

    d = {}
    by = {}
    for nm, v in items(c1):                                # 엔진 종류별 합 → 가장 바쁜 종류 (작업 관리자 방식)
        t = nm.rsplit("engtype_", 1)[-1]
        by[t] = by.get(t, 0) + v
    if by:
        d["g_use"] = int(min(100, round(max(by.values()))))
    mem = [v for _, v in items(c2)]
    if mem:
        d["g_mem"] = round(max(mem) / 1024 ** 3, 1)
    return d


def agent_stats(prev):
    """[메인 리스트] 에 보일 이 PC 상태 — CPU·램·남은 용량·해상도·켜진 시간."""
    import ctypes
    from ctypes import wintypes
    k, u = ctypes.windll.kernel32, ctypes.windll.user32
    d = {}
    try:
        ft = [wintypes.FILETIME() for _ in range(3)]
        k.GetSystemTimes(*(ctypes.byref(f) for f in ft))
        idle, kern, user = ((f.dwHighDateTime << 32) | f.dwLowDateTime for f in ft)
        if prev.get("cpu"):
            i0, k0, u0 = prev["cpu"]
            busy, total = (kern - k0) + (user - u0) - (idle - i0), (kern - k0) + (user - u0)
            d["cpu"] = round(100 * busy / total) if total > 0 else 0
        prev["cpu"] = (idle, kern, user)
    except Exception:
        pass
    try:
        class MS(ctypes.Structure):
            _fields_ = [("len", wintypes.DWORD), ("load", wintypes.DWORD), ("total", ctypes.c_ulonglong),
                        ("avail", ctypes.c_ulonglong), ("a", ctypes.c_ulonglong), ("b", ctypes.c_ulonglong),
                        ("c", ctypes.c_ulonglong), ("e", ctypes.c_ulonglong), ("f", ctypes.c_ulonglong)]
        m = MS()
        m.len = ctypes.sizeof(MS)
        k.GlobalMemoryStatusEx(ctypes.byref(m))
        d["ram"], d["ram_gb"] = int(m.load), round(m.total / 1024 ** 3)
    except Exception:
        pass
    try:                                                   # 고정 디스크 남은 용량 합
        free, mask = 0, k.GetLogicalDrives()
        for i in range(26):
            root = "%s:\\" % chr(65 + i)
            if mask >> i & 1 and k.GetDriveTypeW(root) == 3:
                f = ctypes.c_ulonglong()
                if k.GetDiskFreeSpaceExW(root, ctypes.byref(f), None, None):
                    free += f.value
        d["disk_gb"] = round(free / 1024 ** 3)
    except Exception:
        pass
    try:                                                   # [진단 12-15 '켜 둘수록 렉이 쌓인다'] Moon Viewer 자신이 쌓는 것: 메모리·핸들·그림 핸들·스레드 · ffmpeg 수
        class PMC(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("pf", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in ("peak", "ws", "a", "b", "c", "e", "pu", "pp")]
        me = ctypes.c_void_p(-1)                           # 이 프로세스 (가짜 핸들 -1 — 정수로 넘기면 64비트에서 잘림)
        pm = PMC()
        pm.cb = ctypes.sizeof(PMC)
        ctypes.windll.psapi.GetProcessMemoryInfo(me, ctypes.byref(pm), pm.cb)
        hc = wintypes.DWORD()
        k.GetProcessHandleCount(me, ctypes.byref(hc))
        d["mv"] = [round(pm.pu / 2 ** 20), hc.value, u.GetGuiResources(me, 0), threading.active_count()]

        class PE(ctypes.Structure):
            _fields_ = [("sz", wintypes.DWORD), ("u", wintypes.DWORD), ("pid", wintypes.DWORD), ("h", ctypes.c_void_p), ("m", wintypes.DWORD),
                        ("t", wintypes.DWORD), ("pp", wintypes.DWORD), ("pr", ctypes.c_long), ("f", wintypes.DWORD), ("name", ctypes.c_wchar * 260)]
        k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
        snap = k.CreateToolhelp32Snapshot(2, 0)
        pe, nf = PE(), 0
        pe.sz = ctypes.sizeof(PE)
        ok = k.Process32FirstW(ctypes.c_void_p(snap), ctypes.byref(pe))
        while ok:
            nf += pe.name.lower() == "ffmpeg.exe"
            ok = k.Process32NextW(ctypes.c_void_p(snap), ctypes.byref(pe))
        k.CloseHandle(ctypes.c_void_p(snap))
        d["ffm"] = nf
    except Exception:
        pass
    try:
        gdi = ctypes.windll.gdi32
        u.GetDC.restype = ctypes.c_void_p                  # 64비트 핸들이 잘리지 않게
        u.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        gdi.GetDeviceCaps.argtypes = [ctypes.c_void_p, ctypes.c_int]
        dc = u.GetDC(None)
        res = [gdi.GetDeviceCaps(dc, 118), gdi.GetDeviceCaps(dc, 117)]   # 실제 화소 (DESKTOPHORZRES/VERTRES)
        u.ReleaseDC(None, dc)
        if res[0] > 0:
            prev["res"] = res
        d["res"] = prev.get("res") or res
        sc = ctypes.c_int()
        u.MonitorFromPoint.restype = ctypes.c_void_p
        mon = u.MonitorFromPoint(wintypes.POINT(0, 0), 1)
        if ctypes.windll.shcore.GetScaleFactorForMonitor(ctypes.c_void_p(mon), ctypes.byref(sc)) == 0:
            prev["scale"] = sc.value
    except Exception:
        if prev.get("res"):                                # 한 번 못 읽어도 지난 값으로
            d["res"] = prev["res"]
    if prev.get("scale"):
        d["scale"] = prev["scale"]
    for fn in (hw_names, gpu_pdh):                         # CPU·그래픽카드 이름, 그래픽 사용률·메모리 (12-12 사용자 요청)
        try:
            d.update(fn(prev))
        except Exception:
            pass
    try:
        k.GetTickCount64.restype = ctypes.c_ulonglong
        d["up"] = int(k.GetTickCount64() // 1000)
    except Exception:
        pass
    return d


SUN_QUIET = [""]                                           # Sunshine 알림 끄기 결과 (중계 기록에 남김)


def sunshine_off(cfg):
    """1:1 이 TCP 화면(PyAV)으로만 열리게 된 뒤로 안 쓰는 Sunshine(고화질 Moonlight 송출)을 끈다 — 그래픽 메모리 90~120MB 를 게임에 돌려준다 (12-14 사용자).
    서비스는 멈추고 '수동' 으로 (지우지 않음 — moonview.json 에 "sun_off": false 면 다시 자동으로 켠다)."""
    import ctypes, subprocess
    if not os.path.exists(os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Sunshine")):
        return "Sunshine 없음"
    import importlib.util
    if not importlib.util.find_spec("av"):                 # TCP 화면을 보낼 수 있는 PC 만 (없으면 고화질이 유일한 1:1 길)
        return "PyAV 없음 — 고화질용으로 둠"
    if not ctypes.windll.shell32.IsUserAnAdmin():
        return "관리자 아님"
    if cfg.get("sun_off", True):
        ps = ("Get-Service -Name '*Sunshine*' -EA SilentlyContinue | %{ if ($_.Status -ne 'Stopped') { Stop-Service $_ -Force }; "
              "Set-Service -Name $_.Name -StartupType Manual }; Get-Process sunshine -EA SilentlyContinue | Stop-Process -Force; "
              "(Get-Service -Name '*Sunshine*' -EA SilentlyContinue | %{ $_.Status.ToString() + '/' + $_.StartType }) -join ','")
    else:
        ps = ("Get-Service -Name '*Sunshine*' -EA SilentlyContinue | %{ Set-Service -Name $_.Name -StartupType Automatic; Start-Service -Name $_.Name }; "
              "(Get-Service -Name '*Sunshine*' -EA SilentlyContinue | %{ $_.Status.ToString() + '/' + $_.StartType }) -join ','")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                       creationflags=0x08000000, timeout=90)
    return ("끔 " if cfg.get("sun_off", True) else "다시 켬 ") + (r.stdout or "").strip()[:80]


def minmax_anim(cfg):
    """게임 PC 의 '창 최대화·최소화 움직임'을 끈다 — 1:1 에서 리니지 창을 키우고 줄일 때 늘어났다 줄었다 하며 보였다 (12-15 사용자).
    이 사용자 설정만 바꾼다 (게임은 안 건드림). moonview.json 에 "win_anim": true 면 다시 켠다."""
    import ctypes

    class AI(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("iMinAnimate", ctypes.c_int)]
    u = ctypes.windll.user32
    ai = AI(ctypes.sizeof(AI), 0)
    u.SystemParametersInfoW(0x0048, ai.cbSize, ctypes.byref(ai), 0)          # SPI_GETANIMATION
    want = 1 if cfg.get("win_anim", False) else 0
    if ai.iMinAnimate == want:
        return "창 움직임 %s 그대로" % ("켜짐" if want else "꺼짐")
    ai.iMinAnimate = want
    ok = u.SystemParametersInfoW(0x0049, ai.cbSize, ctypes.byref(ai), 3)    # SPI_SETANIMATION · 저장하고 알림
    return "창 움직임 %s%s" % ("켬" if want else "끔", "" if ok else " 실패")


def sunshine_quiet():
    """게임 PC 오른쪽 아래 Sunshine '연결됨' 알림을 끈다 — 고화질이 붙을 때마다 떠서 클릭을 가리고 끊겨 보인다.
    Sunshine 설정 system_tray = disabled (트레이 아이콘·데스크톱 알림 끔). 설정 파일은 관리자만 고칠 수 있다."""
    import re, ctypes, subprocess
    conf = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Sunshine", "config", "sunshine.conf")
    if not os.path.exists(conf):
        return "Sunshine 없음"
    # nvenc_vbv_increase: 기본은 '한 장 크기 = 평균(속도÷장수) 이하' 라 카드 까기·창 확대처럼 화면이 확 바뀌면
    # 그 장을 뭉개 보낸다(흐렸다가 돌아옴). 100 = 한 장이 평균의 2배까지 — 그 순간만 조금 더 보낸다.
    # fec_percentage: 기본 20 — 한 장 조각 중 20% 만큼 '메움 조각'. 인터넷에서 조각이 몇 개 빠지면 그 장을 못 살려
    # 멈췄다가 흐린 새 장부터 다시 그린다 (12-12 실측: 3분에 6~7번, '19개 받음 < 22개 필요'). 50 = 빠져도 대부분 메운다.
    # keybindings: Moonlight 는 한/영 키를 VK_CONVERT(0x1C)·오른쪽 Alt 를 VK_RMENU(0xA5) 로 보내서 게임 PC 한글 입력기가
    # 못 알아듣는다 (12-13 사용자: Moonlight 로 한글이 안 쳐짐). 둘 다 VK_HANGUL(0x15)로, 한자 키 0x1D→VK_HANJA(0x19).
    # 앞 세 쌍은 Sunshine 기본값(Shift·Ctrl·Alt → 왼쪽) — 이 설정을 쓰면 기본값을 덮으므로 같이 적는다.
    want = {"system_tray": "disabled", "nvenc_vbv_increase": "100", "fec_percentage": "50",
            "keybindings": "[0x10, 0xA0, 0x11, 0xA2, 0x12, 0xA4, 0xA5, 0x15, 0x1C, 0x15, 0x1D, 0x19]"}
    with open(conf, encoding="utf-8-sig") as fp:
        lines = fp.read().splitlines()
    have = {m.group(1): m.group(2).strip() for m in (re.match(r"\s*(\w+)\s*=\s*(.*)$", x) for x in lines) if m}
    if all(have.get(k) == v for k, v in want.items()):
        return "꺼져 있음"
    if not ctypes.windll.shell32.IsUserAnAdmin():
        return "관리자 아님 - 못 끔"
    lines = [x for x in lines if not re.match(r"\s*(%s)\s*=" % "|".join(want), x)] + ["%s = %s" % kv for kv in want.items()]
    with open(conf, "w", encoding="utf-8", newline="\r\n") as fp:
        fp.write("\n".join(lines) + "\n")
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-Service -Name '*Sunshine*' | Restart-Service -Force"],
                       creationflags=0x08000000, timeout=90)
    return "끔" if r.returncode == 0 else "끔(Sunshine 다시 켜기 실패 %d)" % r.returncode


def start_link(path, pyw, script, ico, aumid="MoonView.Board"):
    """시작 메뉴 바로가기에 바둑판 창과 같은 이름표(AppUserModelID)를 단다 — 작업 표시줄에 고정하면
    윈도우가 이 바로가기(MoonView 아이콘·이름)로 고정한다 (없으면 pythonw 의 파이썬 마크로 고정됨)."""
    import ctypes, uuid
    from ctypes import wintypes as wt
    ole = ctypes.windll.ole32
    ole.CoInitialize(None)

    def guid(t):
        return (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(t).bytes_le)

    def fn(obj, i, *at):
        vt = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *at)(vt[i])

    class PK(ctypes.Structure):
        _fields_ = [("g", ctypes.c_ubyte * 16), ("pid", wt.DWORD)]

    class PV(ctypes.Structure):
        _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort),
                    ("r3", ctypes.c_ushort), ("p", ctypes.c_wchar_p), ("pad", ctypes.c_void_p)]
    clsid, i_link = guid("00021401-0000-0000-C000-000000000046"), guid("000214F9-0000-0000-C000-000000000046")
    i_ps, i_pf = guid("886d8eeb-8cf2-4446-8d02-cdba1dbdcf99"), guid("0000010b-0000-0000-C000-000000000046")
    lk = ctypes.c_void_p()
    hr = ole.CoCreateInstance(ctypes.byref(clsid), None, 1, ctypes.byref(i_link), ctypes.byref(lk))
    if hr:
        raise OSError("CoCreateInstance %x" % (hr & 0xFFFFFFFF))
    ps, pf = ctypes.c_void_p(), ctypes.c_void_p()
    try:
        fn(lk, 20, wt.LPCWSTR)(lk, pyw)                                    # SetPath
        fn(lk, 11, wt.LPCWSTR)(lk, '"%s" view' % script)                   # SetArguments
        fn(lk, 9, wt.LPCWSTR)(lk, os.path.dirname(script))                 # SetWorkingDirectory
        if os.path.exists(ico):
            fn(lk, 17, wt.LPCWSTR, ctypes.c_int)(lk, ico, 0)               # SetIconLocation
        fn(lk, 7, wt.LPCWSTR)(lk, "MoonView 바둑판")                        # SetDescription
        qi = fn(lk, 0, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))
        if qi(lk, ctypes.addressof(i_ps), ctypes.byref(ps)):
            raise OSError("IPropertyStore")
        k = PK()
        ctypes.memmove(k.g, uuid.UUID("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3").bytes_le, 16)
        k.pid = 5                                                          # System.AppUserModel.ID
        v = PV()
        v.vt, v.p = 31, aumid
        fn(ps, 6, ctypes.POINTER(PK), ctypes.POINTER(PV))(ps, ctypes.byref(k), ctypes.byref(v))
        fn(ps, 7)(ps)                                                      # Commit
        if qi(lk, ctypes.addressof(i_pf), ctypes.byref(pf)):
            raise OSError("IPersistFile")
        hr = fn(pf, 6, wt.LPCWSTR, wt.BOOL)(pf, path, True)                # Save
        if hr:
            raise OSError("Save %x" % (hr & 0xFFFFFFFF))
    finally:
        for o in (pf, ps, lk):
            if o.value:
                fn(o, 2)(o)


def tailscale_pace(cfg):
    """게임 PC 가 화면 조각을 한꺼번에 쏘지 못하게 Tailscale(tailscaled) 보내기 속도에 상한 — 윈도우 QoS.
    Sunshine 은 한 장을 순간 수백 Mb 로 쏴서 게임 PC 쪽 회선이 넘쳐 조각이 빠진다(멈춤·흐림). 리모트티는 TCP 라 고르게 보냄.
    12-12 이 PC 실측: 상한 없으면 3MB 가 0.1초에 몰려 나가고, 상한을 걸면 다시 켜지 않아도 바로 고르게 펴져 다 나감.
    ActiveStore = 재부팅하면 사라짐 (수신이 켤 때마다 다시 넣는다). 0 이면 뺀다. 중계 PC(집)는 회사 바둑판에 큰 사진을 보내므로 뺀다."""
    import subprocess
    rate = int(cfg.get("ts_pace_bps", 0) or 0)                # 12-12 20시 시험 결과 렉이 심해져 기본 끔 (0 = 정책 지움)
    if cfg.get("hub") and cfg.get("hub") == tailscale_ip():
        rate = 0
    ps = ("$p = Get-NetQosPolicy -Name MoonViewPace -PolicyStore ActiveStore -ErrorAction SilentlyContinue; "
          "if ($p -and [int64]$p.ThrottleRateAction -eq %d) { 'same' } else { "
          "if ($p) { Remove-NetQosPolicy -Name MoonViewPace -PolicyStore ActiveStore -Confirm:$false }; "
          "if (%d -gt 0) { New-NetQosPolicy -Name MoonViewPace -AppPathNameMatchCondition tailscaled.exe "
          "-ThrottleRateActionBitsPerSecond %d -PolicyStore ActiveStore | Out-Null; 'set' } else { 'off' } }") % (rate, rate, rate)
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                       creationflags=0x08000000, timeout=60)
    out = (r.stdout or "").strip().splitlines()[-1:] or [(r.stderr or "").strip()[:80]]
    return {"same": "그대로", "set": "넣음", "off": "없음"}.get(out[0], out[0]) + (" %dMb" % (rate // 1000000) if rate else "")


def sunshine_boost():
    """Sunshine(송출)를 '높음' 우선순위로 — 게임 PC CPU 가 90~99% 일 때 화면 찍기·압축이 차례를 못 받아
    고화질이 흐렸다 멈칫한다 (12-11 실측). 서비스가 다시 켜지면 낮아지므로 주기적으로 다시 확인한다."""
    import ctypes
    from ctypes import wintypes
    k, a = ctypes.WinDLL("kernel32"), ctypes.WinDLL("advapi32")
    k.OpenProcess.restype, k.GetCurrentProcess.restype = ctypes.c_void_p, ctypes.c_void_p
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.SetPriorityClass.argtypes, k.GetPriorityClass.argtypes = [ctypes.c_void_p, wintypes.DWORD], [ctypes.c_void_p]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    try:                                                   # 서비스(SYSTEM) 프로그램을 건드리려면 디버그 권한을 켠다
        class LUID(ctypes.Structure):
            _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.LONG)]

        class TP(ctypes.Structure):
            _fields_ = [("n", wintypes.DWORD), ("luid", LUID), ("attr", wintypes.DWORD)]
        a.OpenProcessToken.argtypes = [ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p)]
        a.AdjustTokenPrivileges.argtypes = [ctypes.c_void_p, wintypes.BOOL, ctypes.POINTER(TP), wintypes.DWORD,
                                            ctypes.c_void_p, ctypes.c_void_p]
        tok, tp = ctypes.c_void_p(), TP(1, LUID(), 2)
        if a.OpenProcessToken(k.GetCurrentProcess(), 0x28, ctypes.byref(tok)) and \
                a.LookupPrivilegeValueW(None, "SeDebugPrivilege", ctypes.byref(tp.luid)):
            a.AdjustTokenPrivileges(tok, False, ctypes.byref(tp), 0, None, None)
            k.CloseHandle(tok)
    except Exception:
        pass
    arr, got = (wintypes.DWORD * 4096)(), wintypes.DWORD()
    ctypes.WinDLL("psapi").EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(got))
    res = []
    for pid in arr[:got.value // 4]:
        if pid and MoonKeys.proc_name(pid) == "sunshine.exe":
            h = k.OpenProcess(0x0200 | 0x1000, False, pid)  # SET_INFORMATION | QUERY_LIMITED
            if not h:
                res.append("못 엶")
                continue
            if k.GetPriorityClass(h) == 0x80:
                res.append("높음")
            else:
                res.append("높임" if k.SetPriorityClass(h, 0x80) else "실패")
            k.CloseHandle(h)
    return ",".join(res) or "Sunshine 안 돎"


SUN_BOOST = [""]
PRIO_PATH = os.path.join(HERE, "moonview_prio.json")      # 우선순위를 바꿔 둔 프로그램 — 수신이 갑자기 꺼져도 다음에 켤 때 되돌린다


def set_prio(pid, cls):
    """CPU 우선순위 + 그래픽카드 일 순서를 같이 (뒤 클라가 그래픽카드를 꽉 써도 만지는 클라가 먼저 그려지게)."""
    import ctypes
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = ctypes.c_void_p
    h = k.OpenProcess(0x0200 | 0x0400, False, pid)        # PROCESS_SET_INFORMATION · QUERY_INFORMATION (LIMITED 면 그래픽카드 일 순서가 거부됨 — 12-12 실측)
    if not h:
        return False
    try:
        try:                                               # D3DKMT: 0 가장 낮음 · 1 아래 · 2 보통 · 3 위
            ctypes.windll.gdi32.D3DKMTSetProcessSchedulingPriorityClass(ctypes.c_void_p(h), {0x40: 0, 0x4000: 1, 0x8000: 3}.get(cls, 2))
        except Exception:
            pass
        return bool(k.SetPriorityClass(ctypes.c_void_p(h), cls))
    finally:
        k.CloseHandle(ctypes.c_void_p(h))


def proc_names():
    """{pid: 실행 파일 이름}"""
    import ctypes
    from ctypes import wintypes
    k, ps = ctypes.windll.kernel32, ctypes.windll.psapi
    arr, got = (wintypes.DWORD * 4096)(), wintypes.DWORD()
    out = {}
    if not ps.EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(got)):
        return out
    k.OpenProcess.restype = ctypes.c_void_p
    for pid in arr[:got.value // 4]:
        h = k.OpenProcess(0x1000, False, pid)
        if h:
            buf, sz = ctypes.create_unicode_buffer(520), wintypes.DWORD(520)
            if k.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, buf, ctypes.byref(sz)):
                out[pid] = os.path.basename(buf.value).lower()
            k.CloseHandle(ctypes.c_void_p(h))
    return out


def game_prio(gp, on, local=False):
    """고화질로 보는 동안 — 이 PC 에서 지금 앞에 있는 게임 클라를 먼저 돌리고, 같은 게임의 뒤 클라들은 양보시킨다.
    (12-12 실측: no17 CPU 94~97% 중 리니지가 60~71% — 클라끼리 나눠 먹어 만지는 클라가 1초에 5장까지 떨어짐.)
    뒤 클라는 CPU 가 남으면 그대로 돌고, 모자랄 때만 기다린다. 보기를 끝내면 모두 원래(보통)로."""
    import ctypes
    from ctypes import wintypes
    ch = gp.setdefault("changed", set())
    if not on:
        if ch:
            for pid in ch:
                set_prio(pid, 0x20)                        # NORMAL
            ch.clear()
            try:
                os.remove(PRIO_PATH)
            except Exception:
                pass
        gp.pop("fg", None)
        return
    u = ctypes.windll.user32
    p = wintypes.DWORD()
    u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(p))
    now = time.time()
    if p.value == gp.get("fg") and now - gp.get("t", 0) < 10:   # 앞 창이 그대로면 10초에 한 번만 (새로 켠 클라도 잡게)
        return
    gp["fg"], gp["t"] = p.value, now
    names = proc_names()
    nm = names.get(p.value)
    same = [pid for pid, n in names.items() if n == nm] if nm and nm not in ("explorer.exe", "pythonw.exe", "python.exe") else []
    if local and (nm or "").lower() != "lineagem.exe":   # 집 PC: 리니지 창을 만지고 있지 않음(퍼플 테두리 단추·바둑판·다른 프로그램) — 모두 원래(보통)대로
        game_prio(gp, False)
        return
    if len(same) >= 2:
        gp["game"] = nm                                    # 여러 클라 게임 이름을 기억
    else:                                                  # 앞 창이 게임 클라가 아님 (바탕화면·다른 프로그램) — 그래도 게임 클라는 모두 양보시킨다
        nm = (gp.get("game") or "lineagem.exe").lower()    # (12-12 no9 실측: 클라 16개가 그래픽카드를 꽉 써서 화면 찍기가 1초 1~20장) · 이름은 소문자로 온다
        same = [pid for pid, n in names.items() if n.lower() == nm]
        if len(same) < 2:
            game_prio(gp, False)
            return
    for pid in same:
        if set_prio(pid, 0x8000 if pid == p.value else 0x40):     # ABOVE_NORMAL / IDLE (가장 낮음 — 12-12 사용자 승인: 뒤 클라는 PC 가 바쁠 때만 기다림)
            ch.add(pid)
    for pid in list(ch - set(same)):
        set_prio(pid, 0x20)
        ch.discard(pid)
    try:
        with open(PRIO_PATH, "w") as fp:
            json.dump(sorted(ch), fp)
    except Exception:
        pass


def agent_one():
    """수신은 한 PC 에 하나만 — 로그온 작업과 시작 프로그램(Run) 둘 다 켜도 겹치지 않게. 업데이트로 다시 켜질 땐 앞 것이 끝나길 8초까지 기다린다."""
    import ctypes
    k = ctypes.windll.kernel32
    k.CreateMutexW.restype = ctypes.c_void_p
    h = k.CreateMutexW(None, True, "Local\\MoonViewSysAgent" if is_system() else "Local\\MoonViewAgent")
    if h and k.GetLastError() == 183:                      # 이미 있음
        r = k.WaitForSingleObject(ctypes.c_void_p(h), 8000)
        if r not in (0, 0x80):                             # 0 = 받음, 0x80 = 앞 것이 끝나며 놓음
            return False
    AGENT_MUTEX.append(h)
    return True


AGENT_MUTEX = []


def is_system():
    """지킴이가 로그인 화면용으로 띄운 수신(SYSTEM 계정)인지."""
    import ctypes
    b, n = ctypes.create_unicode_buffer(80), ctypes.c_ulong(80)
    return bool(ctypes.windll.advapi32.GetUserNameW(b, ctypes.byref(n))) and b.value.upper() == "SYSTEM"


def mutex_there(name):
    import ctypes
    k = ctypes.windll.kernel32
    k.OpenMutexW.restype = ctypes.c_void_p
    h = k.OpenMutexW(0x00100000, False, name)
    if h:
        k.CloseHandle(ctypes.c_void_p(h))
    return bool(h)


def wts_user(sid):
    """그 세션에 로그인한 사용자 이름 — 로그인 화면이면 빈 문자열."""
    import ctypes
    w = ctypes.windll.wtsapi32
    p, n = ctypes.c_void_p(), ctypes.c_ulong()
    if not w.WTSQuerySessionInformationW(None, sid, 5, ctypes.byref(p), ctypes.byref(n)):
        return ""
    try:
        return ctypes.wstring_at(p.value) if p.value else ""
    finally:
        w.WTSFreeMemory(p)


GUARD_TAG = "MoonView guard 1"


def guard_install():
    """'켜져 있고 인터넷만 되면 들어오게' (12-13) — 윈도우 켜질 때 SYSTEM 으로 도는 지킴이 작업을 한 번 등록하고 바로 켠다.
    리모트티처럼 로그인 화면(재부팅 뒤 자동 로그인 꺼짐 — 22대 전부)에서도 붙는다. 관리자로 도는 수신만 할 수 있다."""
    import ctypes, subprocess, base64
    if not ctypes.windll.shell32.IsUserAnAdmin():
        return
    try:
        q = subprocess.run(["schtasks", "/Query", "/TN", "MoonViewGuard", "/XML"], capture_output=True, creationflags=0x08000000, timeout=20)
        if q.returncode == 0 and GUARD_TAG.encode() in q.stdout.replace(b"\x00", b""):
            return
        pyw = sys.executable.replace("python.exe", "pythonw.exe")
        ps = ("$a = New-ScheduledTaskAction -Execute '%s' -Argument '\"%s\" guard' -WorkingDirectory '%s'; "
              "$t = New-ScheduledTaskTrigger -AtStartup; "
              "$p = New-ScheduledTaskPrincipal -UserId 'S-1-5-18' -LogonType ServiceAccount -RunLevel Highest; "
              "$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit 0 "
              "-MultipleInstances IgnoreNew -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -StartWhenAvailable; "
              "Register-ScheduledTask -TaskName 'MoonViewGuard' -Description '%s' -Action $a -Trigger $t -Principal $p -Settings $s -Force | Out-Null; "
              "Start-ScheduledTask -TaskName 'MoonViewGuard'"
              ) % (pyw.replace("'", "''"), os.path.abspath(__file__).replace("'", "''"), HERE.replace("'", "''"), GUARD_TAG)
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand",
                            base64.b64encode(ps.encode("utf-16-le")).decode()], capture_output=True, creationflags=0x08000000, timeout=60)
        log("지킴이 등록", "됨" if r.returncode == 0 else "안 됨 " + r.stderr.decode("cp949", "replace")[:160])
    except Exception as e:
        log("지킴이 등록 오류", repr(e)[:160])


def guard_spawn(sid, extra, role="agent", desk="winsta0\\winlogon"):
    """SYSTEM 권한 그대로 그 세션의 로그인 화면(winsta0\\winlogon)에 수신을 띄운다 — 리모트티·Sunshine 과 같은 방식."""
    import ctypes
    from ctypes import wintypes as W
    a, k = ctypes.windll.advapi32, ctypes.windll.kernel32
    k.GetCurrentProcess.restype = W.HANDLE
    a.OpenProcessToken.argtypes = [W.HANDLE, W.DWORD, ctypes.POINTER(W.HANDLE)]
    a.DuplicateTokenEx.argtypes = [W.HANDLE, W.DWORD, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.POINTER(W.HANDLE)]
    a.SetTokenInformation.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD]

    class SI(ctypes.Structure):
        _fields_ = [("cb", W.DWORD), ("lpReserved", W.LPWSTR), ("lpDesktop", W.LPWSTR), ("lpTitle", W.LPWSTR)] + \
                   [(x, W.DWORD) for x in ("dwX", "dwY", "dwXSize", "dwYSize", "dwXCountChars", "dwYCountChars", "dwFillAttribute", "dwFlags")] + \
                   [("wShowWindow", W.WORD), ("cbReserved2", W.WORD), ("lpReserved2", ctypes.c_void_p),
                    ("hStdInput", W.HANDLE), ("hStdOutput", W.HANDLE), ("hStdError", W.HANDLE)]

    class PI(ctypes.Structure):
        _fields_ = [("hProcess", W.HANDLE), ("hThread", W.HANDLE), ("dwProcessId", W.DWORD), ("dwThreadId", W.DWORD)]
    a.CreateProcessAsUserW.argtypes = [W.HANDLE, W.LPCWSTR, W.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, W.BOOL, W.DWORD,
                                       ctypes.c_void_p, W.LPCWSTR, ctypes.POINTER(SI), ctypes.POINTER(PI)]
    tok, dup = W.HANDLE(), W.HANDLE()
    if not a.OpenProcessToken(k.GetCurrentProcess(), 0xF01FF, ctypes.byref(tok)):
        return "토큰 열기 실패 %d" % k.GetLastError()
    try:
        if not a.DuplicateTokenEx(tok, 0x02000000, None, 2, 1, ctypes.byref(dup)):
            return "토큰 복사 실패 %d" % k.GetLastError()
        sv = W.DWORD(sid)
        if not a.SetTokenInformation(dup, 12, ctypes.byref(sv), 4):
            return "세션 지정 실패 %d" % k.GetLastError()
        si, pi = SI(), PI()
        si.cb, si.lpDesktop = ctypes.sizeof(SI), desk
        pyw = sys.executable.replace("python.exe", "pythonw.exe")
        cmd = ctypes.create_unicode_buffer('"%s" "%s" %s %s' % (pyw, os.path.abspath(__file__), role, " ".join(extra)))
        if not a.CreateProcessAsUserW(dup, None, cmd, None, None, False, 0x08000000, None, HERE, ctypes.byref(si), ctypes.byref(pi)):
            return "띄우기 실패 %d" % k.GetLastError()
        k.CloseHandle(pi.hThread)
        k.CloseHandle(pi.hProcess)
        return "pid %d" % pi.dwProcessId
    finally:
        k.CloseHandle(tok)
        if dup:
            k.CloseHandle(dup)


def run_guard(cfg, extra):
    """SYSTEM 지킴이: 화면 앞 세션이 로그인 화면(로그인한 사람 없음)인데 로그인 화면용 수신이 없으면 띄운다.
    로그인하면 그 수신은 스스로 끝나고, 평소 수신(로그온 작업)이 이어받는다. moonview.py 가 바뀌면 새 코드로 다시 켠다."""
    import ctypes, subprocess
    k = ctypes.windll.kernel32
    k.CreateMutexW.restype = ctypes.c_void_p
    h = k.CreateMutexW(None, True, "Global\\MoonViewGuard")
    if h and k.GetLastError() == 183 and k.WaitForSingleObject(ctypes.c_void_p(h), 8000) not in (0, 0x80):
        return
    log("지킴이 시작", VERSION, "SYSTEM" if is_system() else "(SYSTEM 아님)")
    ts = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Tailscale", "tailscale.exe")
    try:                                                   # Tailscale 이 로그인 전에도 붙어 있게 (설치 때 켜지만 한 번 더 확인)
        out = (subprocess.run([ts, "debug", "prefs"], capture_output=True, creationflags=0x08000000, timeout=20).stdout or b"").decode("utf-8", "replace")
        if '"ForceDaemon": false' in out:
            r = subprocess.run([ts, "set", "--unattended=true"], capture_output=True, creationflags=0x08000000, timeout=30)
            log("Tailscale 로그인 전 연결 켬", "됨" if r.returncode == 0 else (r.stderr or b"").decode("utf-8", "replace")[:120])
        else:
            log("Tailscale 로그인 전 연결", "켜져 있음" if '"ForceDaemon": true' in out else "모름")
    except Exception as e:
        log("Tailscale 확인 오류", repr(e)[:120])
    threading.Thread(target=heal_loop, daemon=True).start()   # 막히는 흔한 경우를 스스로 고침 (12-14)
    me = os.path.abspath(__file__)
    mt = os.path.getmtime(me)
    last = last_inp = 0.0
    while True:
        time.sleep(3)
        try:
            if os.path.getmtime(me) != mt:                 # 업데이트됨 — 새 코드로
                time.sleep(3)
                log("moonview.py 가 바뀜 — 지킴이 다시 켬")
                subprocess.Popen([sys.executable, me, "guard"] + list(extra), cwd=HERE,
                                 creationflags=0x00000008 | 0x00000200, close_fds=True)
                os._exit(0)
            sid = k.WTSGetActiveConsoleSessionId()
            if sid in (0, 0xFFFFFFFF):
                continue
            if wts_user(sid):                              # 로그인함 — SYSTEM 누르기 도우미가 있게 (높은 권한 경고창도 눌리게)
                if not mutex_there("Session\\%d\\MoonViewInp" % sid) and time.time() - last_inp > 15:
                    last_inp = time.time()
                    log("누르기 도우미 띄움", "세션 %d" % sid, guard_spawn(sid, [], "inp", "winsta0\\default"))
                continue
            if mutex_there("Session\\%d\\MoonViewSysAgent" % sid) or time.time() - last < 15:
                continue
            last = time.time()
            log("로그인 화면 — 수신 띄움", "세션 %d" % sid, guard_spawn(sid, extra))
        except Exception as e:
            log("지킴이 오류", repr(e)[:160])


# ───────────────────────── 문뷰 점검 · 스스로 고침 (12-14 베타 사용자 사례) ─────────────────────────
NOWIN = 0x08000000


def ts_exe():
    return os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Tailscale", "tailscale.exe")


def ts_run(*a, timeout=20):
    import subprocess
    return subprocess.run([ts_exe()] + list(a), capture_output=True, creationflags=NOWIN, timeout=timeout)


def ts_status():
    try:
        return json.loads((ts_run("status", "--json").stdout or b"{}").decode("utf-8", "replace"))
    except Exception:
        return {}


def ts_peer(ip, st=None):
    for p in ((st if st is not None else ts_status()).get("Peer") or {}).values():
        if ip in (p.get("TailscaleIPs") or []):
            return p
    return None


def ts_ping(ip):
    try:
        r = ts_run("ping", "-c", "1", "--timeout", "5s", ip, timeout=25)
        return r.returncode == 0 and b"pong" in (r.stdout or b"")
    except Exception:
        return False


def ts_restart():
    """Tailscale 서비스를 다시 켠다 (관리자·SYSTEM 만). 두 PC 가 옛 열쇠를 붙잡아 한쪽으로만 통할 때 풀린다."""
    import subprocess
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "Restart-Service Tailscale -Force"],
                       capture_output=True, creationflags=NOWIN, timeout=90)
    for _ in range(40):
        time.sleep(1)
        if ts_status().get("BackendState") == "Running":
            time.sleep(3)
            return "됨"
    return "안 됨 " + (r.stderr or b"").decode("cp949", "replace").strip()[:120]


def tcp_table():
    """이 PC 의 TCP 연결 목록 [(상태, 내 주소, 내 포트, 상대 주소, 상대 포트)] — 상태 2=기다림(LISTEN) 5=붙음."""
    import ctypes
    ip = ctypes.windll.iphlpapi
    size = ctypes.c_ulong(0)
    ip.GetTcpTable(None, ctypes.byref(size), False)
    buf = ctypes.create_string_buffer(size.value + 8192)
    size = ctypes.c_ulong(len(buf))
    if ip.GetTcpTable(buf, ctypes.byref(size), False):
        return []
    out = []
    for i in range(struct.unpack_from("<I", buf, 0)[0]):
        s, la, lp, ra, rp = struct.unpack_from("<IIIII", buf, 4 + i * 20)
        out.append((s, socket.inet_ntoa(struct.pack("<I", la)), socket.ntohs(lp & 0xFFFF),
                    socket.inet_ntoa(struct.pack("<I", ra)), socket.ntohs(rp & 0xFFFF)))
    return out


def hub_probe(cfg, timeout=5):
    """서버 문을 두드려 본다 → ('ok', 서버 버전) · ('old', '') 문은 열렸는데 대답 없음(옛 서버거나 암호가 다름) · ('no', '') 문이 안 열림."""
    try:
        s = socket.create_connection((cfg["hub"], int(cfg["port"])), timeout)
    except Exception:
        return "no", ""
    try:
        s.settimeout(timeout)
        send_msg(s, T_HELLO, hello(cfg, "check"))
        typ, body = recv_msg(s)
        return "ok", str(json.loads(body.decode("utf-8")).get("ver", ""))
    except Exception:
        return "old", ""
    finally:
        s.close()


def hub_fw(port, fix):
    """서버 PC 방화벽 — 'MoonView hub' 허용 규칙(Tailscale 주소만, 이 포트)과 문뷰 python 을 막는 차단 규칙을 본다.
    fix 면 고친다. 찾은(고친) 것을 한 줄씩 돌려준다 — 빈 목록이면 정상."""
    import subprocess
    d = os.path.dirname(sys.executable)
    py = ",".join("'%s'" % os.path.join(d, x).replace("'", "''") for x in ("python.exe", "pythonw.exe"))
    ps = """[Console]::OutputEncoding = [Text.Encoding]::UTF8
$port = %d; $fix = $%s; $py = @(%s)
$r = Get-NetFirewallRule -DisplayName 'MoonView hub' -ErrorAction SilentlyContinue | Select-Object -First 1
$good = $false
if ($r) { $pf = $r | Get-NetFirewallPortFilter
  $good = ("$($r.Enabled)" -eq 'True') -and ("$($r.Action)" -eq 'Allow') -and ("$($r.Direction)" -eq 'Inbound') -and ("$($pf.LocalPort)" -eq "$port") }
if (-not $good) {
  if ($fix) { Remove-NetFirewallRule -DisplayName 'MoonView hub' -ErrorAction SilentlyContinue
    New-NetFirewallRule -DisplayName 'MoonView hub' -Direction Inbound -Protocol TCP -LocalPort $port -RemoteAddress 100.64.0.0/10 -Action Allow -Profile Any | Out-Null
    "방화벽 문 $port 이 닫혀 있었음 → 다시 엶" } else { "방화벽 문 $port 이 닫혀 있음" } }
Get-NetFirewallApplicationFilter | Where-Object { $py -contains $_.Program } | Get-NetFirewallRule |
  Where-Object { "$($_.Direction)" -eq 'Inbound' -and "$($_.Action)" -eq 'Block' -and "$($_.Enabled)" -eq 'True' } | ForEach-Object {
    if ($fix) { $_ | Remove-NetFirewallRule; "문뷰를 막는 방화벽 규칙 '$($_.DisplayName)' → 지움" } else { "문뷰를 막는 방화벽 규칙 '$($_.DisplayName)' 있음" } }
""" % (int(port), "true" if fix else "false", py)
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand",
                        base64.b64encode(ps.encode("utf-16-le")).decode()], capture_output=True, creationflags=NOWIN, timeout=180)
    return [x.strip() for x in (r.stdout or b"").decode("utf-8", "replace").splitlines() if x.strip()]


def heal_loop():
    """지킴이(SYSTEM) 안에서 — 12-14 베타 사용자를 막았던 두 경우를 스스로 고친다.
    ① 서버 PC: 방화벽 문이 닫혀 있거나 문뷰 python 차단 규칙이 있으면 다시 연다 (30분마다).
    ② 조종받는 PC: 문뷰가 서버에 안 붙은 채 5분 넘게 서버 문이 대답이 없고, 서버는 Tailscale 에 켜져 있으며(ping 됨)
       Tailscale 로 보낸 것만 늘고 받은 것은 0 이면 (두 PC 가 옛 열쇠를 붙잡은 '한쪽 통신') Tailscale 을 다시 켠다 — 1시간에 한 번까지."""
    time.sleep(90)
    last_fw, fail_since, base, last_rs = 0.0, 0.0, None, 0.0
    while True:
        try:
            cfg = load_cfg()
            hub, port, me = str(cfg.get("hub") or ""), int(cfg.get("port") or 47800), tailscale_ip()
            if hub in ("127.0.0.1", "localhost") or (me and hub == me):
                if time.time() - last_fw > 1800:
                    last_fw = time.time()
                    for t in hub_fw(port, True):
                        log("스스로 고침 —", t)
            elif hub.startswith("100.") and me and cfg.get("token"):
                on = any(s == 5 and ra == hub and rp == port for s, la, lp, ra, rp in tcp_table())
                if on or hub_probe(cfg)[0] != "no":
                    fail_since, base = 0.0, None
                else:
                    pr = ts_peer(hub)
                    if not fail_since or not base:
                        fail_since, base = time.time(), pr
                    elif time.time() - fail_since > 300 and time.time() - last_rs > 3600 and pr and pr.get("Online") \
                            and pr.get("TxBytes", 0) > base.get("TxBytes", 0) and pr.get("RxBytes", 0) == base.get("RxBytes", 0) \
                            and ts_ping(hub):
                        last_rs = time.time()
                        log("스스로 고침 — 서버 %s 로 Tailscale 이 한쪽으로만 통함 (5분 동안 보냄 %d · 받음 0) → Tailscale 다시 켬" % (
                            hub, pr.get("TxBytes", 0) - base.get("TxBytes", 0)), ts_restart())
                        fail_since, base = 0.0, None
        except Exception as e:
            log("스스로 고침 오류", repr(e)[:160])
        time.sleep(60)


def desktop_dir():
    import ctypes
    buf = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf) == 0 and buf.value:
        return buf.value
    return os.path.join(os.path.expanduser("~"), "Desktop")


def ico_path(here=None):
    """바로가기·작업 표시줄에 쓸 아이콘 파일 — moonview.ico 와 같은 역할 아이콘 파일(mv_manager/mv_client)이 있으면 그 이름으로.
    윈도우는 아이콘을 파일 이름으로 기억해 두어, moonview.ico 내용만 바꾸면 옛 파란 마크가 계속 보였다 (12-15 집 메인 PC)."""
    here = here or HERE
    ico = os.path.join(here, "moonview.ico")
    try:
        with open(ico, "rb") as f:
            cur = f.read()
        for n in ("mv_manager.ico", "mv_client.ico"):
            p = os.path.join(here, n)
            if os.path.exists(p):
                with open(p, "rb") as f:
                    if f.read() == cur:
                        return p
    except Exception:
        pass
    return ico


def check_lnk():
    """바탕화면에 '문뷰 점검' 아이콘 — 한 번만 만든다 (지운 사람에게 다시 만들지 않게 설정에 표시)."""
    import subprocess
    try:
        if load_cfg().get("check_lnk") or is_system():
            return
        pyw = sys.executable.replace("python.exe", "pythonw.exe")
        ico = ico_path()
        q = lambda s: s.replace("'", "''")
        ps = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut('%s'); $s.TargetPath = '%s'; "
              "$s.Arguments = '\"%s\" check'; $s.WorkingDirectory = '%s'; $s.Description = '문뷰 연결을 점검하고 고칩니다'; %s$s.Save()") % (
            q(os.path.join(desktop_dir(), "문뷰 점검.lnk")), q(pyw), q(os.path.abspath(__file__)), q(HERE),
            ("$s.IconLocation = '%s,0'; " % q(ico)) if os.path.exists(ico) else "")
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand",
                            base64.b64encode(ps.encode("utf-16-le")).decode()], capture_output=True, creationflags=NOWIN, timeout=60)
        if r.returncode == 0:
            save_cfg_items({"check_lnk": 1})
            log("바탕화면에 '문뷰 점검' 아이콘 만듦")
    except Exception as e:
        log("점검 아이콘 오류", repr(e)[:160])


def moon_procs():
    """켜져 있는 문뷰 종류 {'hub','agent','view','guard'}."""
    import subprocess, re
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "[Console]::OutputEncoding = [Text.Encoding]::UTF8; Get-CimInstance Win32_Process -Filter \"name like 'python%'\" | % { $_.CommandLine }"],
                           capture_output=True, creationflags=NOWIN, timeout=60)
        return set(re.findall(r'moonview\.py"?\s+(\w+)', (r.stdout or b"").decode("utf-8", "replace")))
    except Exception:
        return set()


def check_run(cfg, fix, say):
    """'문뷰 점검' 본체 — 이 PC 의 연결을 차례로 보고, fix(관리자)면 고칠 수 있는 건 고친다.
    say(상태, 글): 상태 ok · fix(고침) · bad(직접 해야 함) · info. 연결 암호는 절대 글에 넣지 않는다."""
    import subprocess, winreg
    say("info", "문뷰 %s · PC 이름 %s · %s" % (ver_disp(VERSION), socket.gethostname(), time.strftime("%Y-%m-%d %H:%M")))
    if not fix:
        say("bad", "관리자 [예] 를 안 눌러서 살펴보기만 합니다 (고치기는 못 함) — 아이콘을 다시 눌러 [예]")
    run = {}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as k:
            for n in ("MoonViewHub", "MoonViewAgent"):
                try:
                    run[n] = winreg.QueryValueEx(k, n)[0]
                except OSError:
                    pass
    except OSError:
        pass
    procs = moon_procs()
    is_hub = "MoonViewHub" in run or "hub" in procs
    is_agent = "MoonViewAgent" in run or "agent" in procs
    has_view = os.path.exists(os.path.join(desktop_dir(), "MoonView 보기.lnk")) or "view" in procs
    roles = [n for n, y in (("24시간 서버 PC", is_hub), ("조종받는 PC", is_agent), ("조종하는 PC (바둑판)", has_view)) if y]
    say("info", "이 PC 에 깔린 것: " + (" · ".join(roles) or "없음"))

    def start(cmd, what):
        try:
            subprocess.Popen(cmd, cwd=HERE, creationflags=NOWIN)
            time.sleep(6)
        except Exception as e:
            say("bad", "%s 켜기 실패 %r" % (what, e))

    # ── Tailscale
    if not os.path.exists(ts_exe()):
        say("bad", "Tailscale 이 깔려 있지 않습니다 → 받은 설치 파일을 다시 실행하세요")
        return
    st = ts_status()
    me = ((st.get("Self") or {}).get("TailscaleIPs") or [""])[0]
    if st.get("BackendState") != "Running":
        say("bad", "Tailscale 이 꺼져 있거나 로그인이 안 됐습니다 (%s) → 작업 표시줄 오른쪽 Tailscale 아이콘을 눌러 연결(Connect)·로그인" %
            st.get("BackendState", "모름"))
        return
    acct = ((st.get("User") or {}).get(str((st.get("Self") or {}).get("UserID"))) or {}).get("LoginName", "")
    say("ok", "Tailscale 켜짐 — 이 PC 주소 %s%s" % (me, (" · 계정 %s…" % acct[:4]) if acct else ""))
    peers = [p for p in (st.get("Peer") or {}).values()]

    # ── 연결 정보
    hub, port = str(cfg.get("hub") or ""), int(cfg.get("port") or 47800)
    here = hub in ("127.0.0.1", "localhost") or hub == me
    if not cfg.get("token") or not hub or (hub in ("127.0.0.1", "localhost") and not is_hub):
        say("bad", "이 PC 에 서버 연결 정보가 없습니다 → 받은 설치 파일을 다시 실행하고 서버 PC 의 연결 코드를 넣으세요")
        return
    if here and not is_hub:
        say("bad", "이 PC 가 서버로 적혀 있는데 서버 프로그램이 없습니다 → 이 PC 에서 '1_문뷰_24시간켜둘서버PC.exe' 를 실행하세요")
    if is_hub and not here:
        say("bad", "이 PC 에 서버가 깔려 있는데, 이 PC 는 다른 서버(%s)에 붙게 적혀 있습니다 — 서버가 두 대입니다. "
                   "24시간 켜 둘 PC 한 대에서만 1번 파일을 실행하고, 나머지는 그 연결 코드로 다시 설치하세요" % hub)

    if is_hub and here:
        say("info", "── 이 PC 는 서버입니다 (주소 %s, 문 %d)" % (me, port))
        if "hub" not in procs and fix and "MoonViewHub" in run:
            start(run["MoonViewHub"], "서버")
            procs = moon_procs()
            say("fix" if "hub" in procs else "bad", "서버 프로그램이 꺼져 있었음 → " + ("켬" if "hub" in procs else "켜지지 않음 (C:\\MoonView\\moonview_hub.log 확인)"))
        elif "hub" not in procs:
            say("bad", "서버 프로그램이 꺼져 있습니다 → 이 PC 를 다시 시작하거나 1번 파일을 다시 실행하세요")
        else:
            say("ok", "서버 프로그램 켜짐")
        tbl = tcp_table()
        say("ok" if any(s == 2 and lp == port for s, la, lp, ra, rp in tbl) else "bad", "문 %d 을 열고 기다리는 중" % port
            if any(s == 2 and lp == port for s, la, lp, ra, rp in tbl) else "문 %d 이 열려 있지 않습니다 (서버가 막 켜졌으면 10초 뒤 [다시 점검])" % port)
        try:
            fw = hub_fw(port, fix)
        except Exception as e:
            fw = ["방화벽 확인 오류 %r" % e]
        for t in fw:
            say("fix" if fix and "→" in t else "bad", t)
        if not fw:
            say("ok", "방화벽 — 문뷰 문이 열려 있음")
        conns = {ra for s, la, lp, ra, rp in tcp_table() if s == 5 and lp == port and ra not in ("127.0.0.1", me)}
        name = {ip: (p.get("HostName") or "?") for p in peers for ip in (p.get("TailscaleIPs") or [])}
        say("info", "지금 서버에 붙은 다른 PC %d대: %s" % (len(conns), ", ".join("%s(%s)" % (name.get(ip, "?"), ip) for ip in sorted(conns)) or "없음"))
        miss = [p for p in peers if p.get("Online") and str(p.get("OS", "")).lower() == "windows"
                and not set(p.get("TailscaleIPs") or []) & conns]
        if miss:
            say("info", "Tailscale 에는 켜져 있는데 문뷰가 안 붙은 PC: %s → 그 PC 에서도 '문뷰 점검' 을 눌러 보세요" %
                ", ".join("%s(%s)" % (p.get("HostName") or "?", (p.get("TailscaleIPs") or ["?"])[0]) for p in miss))
    elif not here:
        say("info", "── 서버 %s (문 %d) 에 붙는지 확인" % (hub, port))
        p = ts_peer(hub, st)
        if not p:
            say("bad", "서버 주소 %s 가 이 PC 의 Tailscale 목록에 없습니다 → 서버 PC 와 같은 Tailscale 계정인지 확인하세요 "
                       "(서버 PC 의 점검 결과 '계정' 과 비교)" % hub)
        elif not p.get("Online"):
            say("bad", "서버 PC(%s)가 꺼져 있거나 Tailscale 이 끊겨 있습니다 → 서버 PC 를 켜고, 거기서 '문뷰 점검' 을 눌러 보세요" % (p.get("HostName") or hub))
        else:
            say("ok", "서버 PC %s 가 Tailscale 에 켜져 있음" % (p.get("HostName") or hub))
            pong = ts_ping(hub)
            say("ok" if pong else "bad", "Tailscale 신호가 서버까지 닿음" if pong else "Tailscale 신호가 서버까지 안 닿음 → 서버 PC 에서 '문뷰 점검'")
            r, ver = hub_probe(cfg)
            if r == "no" and fix and pong:
                say("info", "서버 문이 대답하지 않습니다 — Tailscale 을 다시 켜 보는 중 (10~30초)...")
                res = ts_restart()
                r, ver = hub_probe(cfg)
                say("fix" if r != "no" else "info", "Tailscale 다시 켬 (%s)%s" % (res, " → Tailscale 이 한쪽으로만 통하던 문제 해결" if r != "no" else ""))
            if r == "ok":
                say("ok", "서버 문 열림 · 연결 암호 맞음 (서버 버전 %s)" % ver)
            elif r == "old":
                say("info", "서버 문은 열림 — 다만 서버가 대답을 안 합니다: 서버가 옛 버전이거나, 연결 코드가 다른 서버 것입니다")
            else:
                say("bad", "서버 문이 안 열립니다 → 서버 PC 에서 '문뷰 점검' 을 눌러 주세요 (서버 방화벽을 고칩니다)")

    if is_agent:
        say("info", "── 조종받는 PC 프로그램")
        if "agent" not in procs and fix and "MoonViewAgent" in run:
            start(run["MoonViewAgent"], "화면 보내기")
            procs = moon_procs()
            say("fix" if "agent" in procs else "bad", "화면 보내기 프로그램이 꺼져 있었음 → " + ("켬" if "agent" in procs else "켜지지 않음"))
        elif "agent" not in procs:
            say("bad", "화면 보내기 프로그램이 꺼져 있습니다 → 이 PC 를 다시 시작하세요")
        else:
            say("ok", "화면 보내기 프로그램 켜짐")
        tgt = {hub} | ({"127.0.0.1", me} if here else set())
        time.sleep(1)
        on = any(s == 5 and ra in tgt and rp == port for s, la, lp, ra, rp in tcp_table())
        say("ok" if on else "bad", "서버에 붙어 있음 — 바둑판에 이 PC 가 보여야 정상" if on else
            "아직 서버에 안 붙었습니다 (방금 고쳤으면 20초 뒤 [다시 점검])")
        q = subprocess.run(["schtasks", "/Query", "/TN", "MoonViewGuard"], capture_output=True, creationflags=NOWIN, timeout=20)
        if q.returncode != 0 and fix:
            guard_install()
            q = subprocess.run(["schtasks", "/Query", "/TN", "MoonViewGuard"], capture_output=True, creationflags=NOWIN, timeout=20)
            say("fix" if q.returncode == 0 else "bad", "지킴이(막히면 스스로 고침)가 없었음 → " + ("등록함" if q.returncode == 0 else "등록 안 됨"))
        else:
            say("ok" if q.returncode == 0 else "bad", "지킴이 등록됨 — 막히면 스스로 고칩니다" if q.returncode == 0 else
                "지킴이가 등록 안 됨 → 아이콘을 다시 눌러 관리자 [예]")

    if has_view:
        try:
            with open(os.path.join(HERE, "moonview_view.log"), encoding="utf-8", errors="replace") as f:
                tail = f.readlines()[-400:]
            today = time.strftime("%m-%d ")
            bad = [x.strip() for x in tail if x.startswith(today) and ("끊김" in x or "끊겼" in x or "오류" in x)]
            if bad:
                say("info", "바둑판 기록 — 오늘 끊김·오류 %d번, 마지막: %s" % (len(bad), bad[-1][:150]))
            else:
                say("ok", "바둑판 기록 — 오늘 끊김·오류 없음")
        except FileNotFoundError:
            say("info", "바둑판 기록 없음 (아직 한 번도 안 열었음)")
        except Exception as e:
            say("info", "바둑판 기록 읽기 오류 %r" % e)


def run_check(cfg):
    """바탕화면 '문뷰 점검' — 관리자 [예] 를 받아 점검·고침을 하고, 결과를 창과 바탕화면 글 파일로 보여 준다."""
    import ctypes, queue, tkinter as tk
    admin = bool(ctypes.windll.shell32.IsUserAnAdmin())
    if not admin and "--noadmin" not in sys.argv:
        r = ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, '"%s" check' % os.path.abspath(__file__), HERE, 1)
        if r > 32:
            return                                         # 관리자 창이 이어서 한다
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    root.title("문뷰 점검")
    root.configure(bg="#ffffff")
    try:
        root.iconbitmap(os.path.join(HERE, "moonview.ico"))
    except Exception:
        pass
    tk.Label(root, text="문뷰 점검 — 이 PC 의 연결을 살펴보고, 고칠 수 있는 것은 고칩니다", bg="#ffffff", fg="#0f172a",
             font=("맑은 고딕", 13, "bold"), anchor="w").pack(fill="x", padx=16, pady=(12, 4))
    tx = tk.Text(root, font=("맑은 고딕", 11), wrap="word", width=92, height=26, bd=0, padx=14, pady=8,
                 bg="#f8fafc", fg="#334155", spacing1=3)
    tx.pack(fill="both", expand=True, padx=16)
    for k, c in (("ok", "#15803d"), ("fix", "#1d4ed8"), ("bad", "#b91c1c"), ("info", "#475569")):
        tx.tag_configure(k, foreground=c)
    bar = tk.Frame(root, bg="#ffffff")
    bar.pack(fill="x", padx=16, pady=10)
    msg = tk.Label(bar, text="점검 중… (1분쯤 걸릴 수 있습니다)", bg="#ffffff", fg="#475569", font=("맑은 고딕", 10), anchor="w")
    msg.pack(side="left", fill="x", expand=True)
    q, lines, busy = queue.Queue(), [], [False]
    MARK = {"ok": "✔ ", "fix": "➜ 고침: ", "bad": "✖ ", "info": "   "}

    def say(kind, text):
        q.put((kind, text))
        log("점검", kind, text)

    def work():
        try:
            check_run(load_cfg(), admin, say)
        except Exception as e:
            import traceback
            say("bad", "점검 도중 오류 %r" % e)
            log("점검 오류", traceback.format_exc())
        q.put(None)

    def go():
        if busy[0]:
            return
        busy[0] = True
        tx.configure(state="normal")
        tx.delete("1.0", "end")
        lines.clear()
        msg.configure(text="점검 중… (1분쯤 걸릴 수 있습니다)", fg="#475569")
        threading.Thread(target=work, daemon=True).start()

    def pump():
        try:
            while True:
                it = q.get_nowait()
                if it is None:
                    busy[0] = False
                    n_bad = sum(1 for k, _ in lines if k == "bad")
                    try:
                        path = os.path.join(desktop_dir(), "문뷰_점검결과.txt")
                        with open(path, "w", encoding="utf-8-sig", newline="\r\n") as f:
                            f.write("\n".join(MARK[k] + t for k, t in lines) + "\n")
                        saved = " · 바탕화면 '문뷰_점검결과.txt' 에 저장 (안 풀리면 이 파일을 보내 주세요)"
                    except Exception:
                        saved = ""
                    msg.configure(text=("끝 — 문제 없음" if not n_bad else "끝 — 직접 해야 할 것 %d개 (빨간 줄)" % n_bad) + saved,
                                  fg="#15803d" if not n_bad else "#b91c1c")
                    continue
                kind, text = it
                lines.append((kind, text))
                tx.insert("end", MARK[kind] + text + "\n", kind)
                tx.see("end")
        except queue.Empty:
            pass
        root.after(150, pump)

    def copy():
        root.clipboard_clear()
        root.clipboard_append("\n".join(MARK[k] + t for k, t in lines))
        msg.configure(text="결과를 복사했습니다 — 카톡에 붙여넣으세요", fg="#15803d")

    for t, fn in (("닫기", root.destroy), ("결과 복사", copy), ("다시 점검", go)):
        tk.Button(bar, text=t, command=fn, font=("맑은 고딕", 10), relief="flat", bg="#e2e8f0", padx=14, pady=4,
                  cursor="hand2").pack(side="right", padx=(6, 0))
    go()
    pump()
    root.mainloop()


def sys_agent_watch():
    """로그인 화면용 수신: 누가 로그인해 평소 수신이 켜지면(또는 로그인 2분 지나면) 끝낸다."""
    import ctypes
    k = ctypes.windll.kernel32
    sid = ctypes.c_ulong()
    k.ProcessIdToSessionId(k.GetCurrentProcessId(), ctypes.byref(sid))
    seen = 0.0
    while True:
        time.sleep(3)
        if mutex_there("Local\\MoonViewAgent"):
            log("평소 수신이 켜짐 — 로그인 화면용 수신 끝")
            os._exit(0)
        if wts_user(sid.value):
            seen = seen or time.time()
            if time.time() - seen > 120:
                log("로그인 뒤 2분 — 로그인 화면용 수신 끝")
                os._exit(0)
        else:
            seen = 0.0


def nv_frl(want, exe="lineagem.exe"):
    """NVIDIA 드라이버 프로필로 리니지 '최대 프레임 속도' 걸기 (want=0 이면 지움). 절전 풀면 CPU 100% 라서 (12-13 no10 시험)."""
    import ctypes
    US, FRL = 4096, 0x10835002                             # NvAPI_UnicodeString = NvU16[2048], FRL_FPS_ID
    nv = ctypes.WinDLL("nvapi64.dll")
    qi = nv.nvapi_QueryInterface
    qi.restype, qi.argtypes = ctypes.c_void_p, [ctypes.c_uint]
    P, B = ctypes.c_void_p, ctypes.c_char_p

    def fn(i, *a):
        return ctypes.WINFUNCTYPE(ctypes.c_int, *a)(qi(i))

    def us(t):
        b = t.encode("utf-16-le")
        return b + b"\0" * (US - len(b))

    def u32(v):
        return int(v).to_bytes(4, "little")
    SSZ, ASZ, PSZ = 4 + US + 20 + 8200, 8 + US * 5 + 4, 4 + US + 16   # NVDRS_SETTING_V1 · APPLICATION_V4 · PROFILE_V1
    if fn(0x0150e828)():
        raise OSError("NvAPI 없음")
    h = P()
    fn(0x0694d52e, ctypes.POINTER(P))(ctypes.byref(h))
    try:
        if fn(0x375dbd6b, P)(h):
            raise OSError("설정 읽기 실패")
        prof = P()
        app = ctypes.create_string_buffer(u32(ASZ | 4 << 16) + b"\0" * (ASZ - 4), ASZ)
        if fn(0xeee566b2, P, B, ctypes.POINTER(P), B)(h, us(exe), ctypes.byref(prof), app):
            if not want:
                return "프로필 없음"
            pn = us("MoonView LineageM")
            if fn(0x7e4a9a0b, P, B, ctypes.POINTER(P))(h, pn, ctypes.byref(prof)):
                r = fn(0xcc176068, P, B, ctypes.POINTER(P))(h, ctypes.create_string_buffer(u32(PSZ | 1 << 16) + pn + b"\0" * 16, PSZ), ctypes.byref(prof))
                if r:
                    raise OSError("프로필 만들기 %d" % r)
            r = fn(0x4347a9de, P, P, B)(h, prof, ctypes.create_string_buffer(u32(ASZ | 4 << 16) + u32(0) + us(exe) + us("LineageM") + b"\0" * (ASZ - 8 - US * 2), ASZ))
            if r:
                raise OSError("프로그램 붙이기 %d" % r)
        if want:
            r = fn(0x577dd202, P, P, B)(h, prof, ctypes.create_string_buffer(u32(SSZ | 1 << 16) + b"\0" * US + u32(FRL) + b"\0" * 16 + b"\0" * 4100 + u32(want) + b"\0" * 4096, SSZ))
        else:
            r = fn(0xe4a26362, P, P, ctypes.c_uint)(h, prof, FRL)
            r = 0 if r == -160 else r
        if r or fn(0xfcbc7e14, P)(h):
            raise OSError("설정 저장 실패 %d" % r)
        return "1초 %d장" % want if want else "제한 지움"
    finally:
        fn(0xdad9cff8, P)(h)


def amd_frl(want):
    """AMD 그래픽카드(ADLX) — 카드 전체의 최대 프레임(FRTC, 안 되면 Radeon Chill). want<0 읽기만, 0 끄기, N 이면 1초 N장.
    AMD 는 프로그램별 설정이 없어 카드 전체에 건다 (게임 PC 는 리니지만 돈다). 잘못되면 죽을 수 있어 따로 띄운 프로세스에서만 부른다."""
    import ctypes
    from ctypes import c_void_p as P, c_int, c_uint, c_ubyte, POINTER, byref
    dll = ctypes.CDLL("amdadlx64.dll")
    qv, init, term = dll.ADLXQueryFullVersion, dll.ADLXInitialize, dll.ADLXTerminate
    qv.argtypes, init.argtypes = [POINTER(ctypes.c_uint64)], [ctypes.c_uint64, POINTER(P)]
    ver = ctypes.c_uint64()
    if qv(byref(ver)):
        raise OSError("ADLX 버전 못 읽음")
    sysp = P()
    r = init(ver.value, byref(sysp))
    if r:
        raise OSError("ADLX 시작 %d" % r)

    def call(o, i, *a, at=(), rt=c_int):
        vt = ctypes.cast(o, POINTER(POINTER(P)))[0]
        return ctypes.WINFUNCTYPE(rt, P, *at)(vt[i])(o, *a)

    class RNG(ctypes.Structure):
        _fields_ = [("lo", c_int), ("hi", c_int), ("step", c_int)]
    out, rel = [], []
    try:
        gl, s3 = P(), P()
        if call(sysp, 1, byref(gl), at=[POINTER(P)]) or call(sysp, 7, byref(s3), at=[POINTER(P)]):
            raise OSError("ADLX 카드 목록 못 읽음")
        rel += [gl, s3]
        for gi in range(call(gl, 3, rt=c_uint)):
            g = P()
            if call(gl, 11, gi, byref(g), at=[c_uint, POINTER(P)]):
                continue
            rel.append(g)
            f, c = P(), P()
            call(s3, 9, g, byref(f), at=[P, POINTER(P)])
            call(s3, 4, g, byref(c), at=[P, POINTER(P)])
            rel += [x for x in (f, c) if x.value]
            sup, en, v, rg = c_ubyte(), c_ubyte(), c_int(), RNG()
            fs = f.value and not call(f, 3, byref(sup), at=[POINTER(c_ubyte)]) and sup.value
            if fs:
                call(f, 4, byref(en), at=[POINTER(c_ubyte)]); call(f, 5, byref(rg), at=[POINTER(RNG)]); call(f, 6, byref(v), at=[POINTER(c_int)])
                out.append("FRTC 켜짐%d %d장 (%d~%d)" % (en.value, v.value, rg.lo, rg.hi))
                if want == 0:
                    call(f, 7, 0, at=[c_ubyte])
                elif want > 0:
                    r2 = call(f, 7, 1, at=[c_ubyte]); r1 = call(f, 8, max(rg.lo, min(rg.hi, want)), at=[c_int])   # 꺼져 있으면 장 수가 안 바뀐다 (no4: 3=실패) — 켜고 나서
                    out.append("→ FRTC %d장 (%d,%d)" % (max(rg.lo, min(rg.hi, want)), r1, r2))
                    continue
            else:
                out.append("FRTC 안 됨")
            sup = c_ubyte()
            if c.value and not call(c, 3, byref(sup), at=[POINTER(c_ubyte)]) and sup.value:
                lo, hi = c_int(), c_int()
                call(c, 4, byref(en), at=[POINTER(c_ubyte)]); call(c, 5, byref(rg), at=[POINTER(RNG)])
                call(c, 6, byref(lo), at=[POINTER(c_int)]); call(c, 7, byref(hi), at=[POINTER(c_int)])
                out.append("Chill 켜짐%d %d~%d장 (%d~%d)" % (en.value, lo.value, hi.value, rg.lo, rg.hi))
                if want == 0 and en.value and hi.value <= 60:
                    call(c, 8, 0, at=[c_ubyte])
                elif want > 0 and not fs:
                    w = max(rg.lo, min(rg.hi, want))
                    r1 = call(c, 10, w, at=[c_int]); r2 = call(c, 9, w, at=[c_int]); r3 = call(c, 8, 1, at=[c_ubyte])
                    out.append("→ Chill %d장 (%d,%d,%d)" % (w, r1, r2, r3))
            else:
                out.append("Chill 안 됨")
    finally:
        for x in reversed(rel):
            try:
                call(x, 1, rt=ctypes.c_long)
            except Exception:
                pass
        term()
    return " · ".join(out) or "AMD 카드 없음"


def amd_frl_proc(want):
    """amd_frl 을 따로 띄운 python 으로 — ADLX 가 잘못돼 죽어도 수신은 안 죽게."""
    import subprocess
    exe = os.path.join(os.path.dirname(sys.executable), "python.exe")
    r = subprocess.run([exe if os.path.exists(exe) else sys.executable, os.path.abspath(__file__), "amdfrl", str(want)],
                       capture_output=True, timeout=60, creationflags=0x08000000, cwd=HERE,
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    t = (r.stdout or b"").decode("utf-8", "replace").strip()
    return "AMD " + (t or "끝남 %s %s" % (r.returncode, (r.stderr or b"")[-200:].decode("utf-8", "replace")))


def frl_watch():
    """moonview_frl.txt (숫자) 가 있는 PC 만 — 바뀔 때마다 그 값으로. 파일을 지우면 제한도 지운다."""
    path, last = os.path.join(HERE, "moonview_frl.txt"), None
    while True:
        try:
            want = int(open(path).read().strip() or 0) if os.path.exists(path) else (0 if last else None)
            if want is not None and want != last:
                try:
                    res = nv_frl(min(240, want)) if want >= 0 else amd_frl_proc(-1)   # 음수 = AMD 읽기만 (시험)
                except OSError as e:               # NVIDIA 아님 — AMD 로 (음수는 읽기만)
                    if not (isinstance(e, FileNotFoundError) or "NvAPI 없음" in str(e)):
                        raise
                    res = amd_frl_proc(max(-1, min(240, want)))
                log("리니지 최대 프레임", res)
                last = want
        except Exception as e:
            log("리니지 최대 프레임 실패", repr(e)[:120])
            last = want
        time.sleep(10)


def agent_logon_task():
    """윈도우 '로그온 작업'으로도 켜지게 — 시작 프로그램(Run)은 바탕화면(탐색기)이 뜬 뒤에야 켜져서, 업데이트 뒤
    'PC 설정이 거의 완료되었습니다' 같은 전체 화면이 떠 있는 동안 상황판에 '연결 끊김'으로 나왔다 (12-13 no17, 리모트티는 붙음).
    관리자 권한 없이 되는 방법(Register-ScheduledTask · 이 사용자 · 보통 권한)으로 한 번만 등록한다.
    2분마다 다시 깨움 — 수신이 죽어 있으면 그때 켜지고, 살아 있으면 새 것은 agent_one 에서 바로 꺼진다 ("켜져 있고 인터넷만 되면 들어오게", 12-13).
    'PC 설정이 거의 완료되었습니다' 권유 화면도 끈다 (설정 > 알림 > '장치 설정을 완료하는 방법 제안' 과 같음 — 이 사용자만)."""
    import subprocess, base64, winreg
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\UserProfileEngagement") as kk:
            winreg.SetValueEx(kk, "ScoobeSystemSettingEnabled", 0, winreg.REG_DWORD, 0)
    except Exception as e:
        log("설정 권유 화면 끄기 오류", repr(e)[:120])
    try:
        q = subprocess.run(["schtasks", "/Query", "/TN", "MoonViewAgent", "/XML"], capture_output=True, creationflags=0x08000000, timeout=20)
        if q.returncode == 0 and b"PT2M" in q.stdout.replace(b"\x00", b""):
            return
        pyw = sys.executable.replace("python.exe", "pythonw.exe")
        me = os.path.abspath(__file__)
        ps = ("$u = \"$env:USERDOMAIN\\$env:USERNAME\"; "
              "$a = New-ScheduledTaskAction -Execute '%s' -Argument '\"%s\" agent' -WorkingDirectory '%s'; "
              "$t = New-ScheduledTaskTrigger -AtLogOn -User $u; "
              "$t.Repetition = (New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 2)).Repetition; "
              "$p = New-ScheduledTaskPrincipal -UserId $u -LogonType Interactive -RunLevel Limited; "
              "$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit 0 -MultipleInstances IgnoreNew; "
              "Register-ScheduledTask -TaskName 'MoonViewAgent' -Action $a -Trigger $t -Principal $p -Settings $s -Force | Out-Null"
              ) % (pyw.replace("'", "''"), me.replace("'", "''"), HERE.replace("'", "''"))
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand",
                            base64.b64encode(ps.encode("utf-16-le")).decode()], capture_output=True, creationflags=0x08000000, timeout=60)
        log("로그온 작업 등록", "됨" if r.returncode == 0 else "안 됨 " + r.stderr.decode("cp949", "replace")[:160])
    except Exception as e:
        log("로그온 작업 등록 오류", repr(e)[:160])


TRAY = {"on": False, "hwnd": 0}                            # 중계에 붙어 있는지 (알림 영역 아이콘 글)
OFF_PATH = os.path.join(HERE, "moonview_off.json")        # 알림 영역 '종료' 로 끈 표시 — 다시 부팅하면 풀린다


def boot_time():
    import ctypes
    k = ctypes.windll.kernel32
    k.GetTickCount64.restype = ctypes.c_ulonglong
    return time.time() - k.GetTickCount64() / 1000.0


def agent_off_now():
    """알림 영역 '종료' 로 끈 뒤면 True — 2분마다 깨우는 로그온 작업이 다시 켜지 않게. 다시 부팅하면 풀린다."""
    try:
        with open(OFF_PATH) as f:
            b = float(json.load(f)["boot"])
    except Exception:
        return False
    if abs(b - boot_time()) < 120:
        return True
    try:
        os.remove(OFF_PATH)
    except Exception:
        pass
    return False


def agent_off_clear():
    """바둑판·Client 바로가기를 직접 켜면 '종료' 를 풀고 수신을 다시 켠다."""
    if not os.path.exists(OFF_PATH):
        return
    try:
        os.remove(OFF_PATH)
    except Exception:
        return
    import subprocess
    pyw = sys.executable.replace("python.exe", "pythonw.exe")
    subprocess.Popen([pyw, os.path.abspath(__file__), "agent"], cwd=HERE, creationflags=NOWIN)
    log("종료 풀림 — 수신 다시 켬")


def view_kill():
    """이 PC 의 바둑판(view)을 끈다 → 끈 개수."""
    import subprocess
    ps = ("$n = 0; Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | "
          "Where-Object { $_.CommandLine -match 'moonview\\.py.? view(\\s|$)' } | "
          "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; $n++ }; $n")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, creationflags=NOWIN, timeout=60)
        return int((r.stdout.decode("ascii", "ignore").strip().splitlines() or ["0"])[-1])
    except Exception:
        return 0


def prio_restore():
    """게임 클라 우선순위를 원래(보통)대로 — 수신을 끄기 전에."""
    try:
        with open(PRIO_PATH) as fp:
            for pid in json.load(fp):
                set_prio(int(pid), 0x20)
        os.remove(PRIO_PATH)
    except Exception:
        pass


def tray_reconnect():
    """알림 영역 '재접속' — 수신을 새로 켜고(중계에 다시 붙음), 바둑판이 떠 있었으면 바둑판도 새로."""
    import subprocess
    log("알림 영역 — 재접속")
    n = view_kill()
    prio_restore()
    pyw = sys.executable.replace("python.exe", "pythonw.exe")
    me = os.path.abspath(__file__)
    subprocess.Popen([pyw, me, "agent"], cwd=HERE, creationflags=NOWIN)   # 새 수신은 이 수신이 끝나길 기다렸다 켜짐 (agent_one)
    if n:
        subprocess.Popen([pyw, me, "view"], cwd=HERE, creationflags=NOWIN)
    tray_del()
    os._exit(0)


def tray_quit():
    """알림 영역 '종료' — 이 PC 의 문뷰(수신·바둑판)를 끈다. 다시 부팅하거나 바로가기로 켤 때까지 꺼져 있다. 중계는 그대로."""
    import ctypes
    if ctypes.windll.user32.MessageBoxW(TRAY["hwnd"], "이 PC 의 Moon Viewer 를 끌까요?\n\n다시 켜려면 PC 를 다시 켜거나 바탕화면의 Moon Viewer 를 누르세요.",
                                        "Moon Viewer", 0x4 | 0x20 | 0x40000 | 0x10000) != 6:   # 예/아니요 · 물음표 · 맨 위 · 앞으로
        return
    log("알림 영역 — 종료")
    try:
        with open(OFF_PATH, "w") as f:
            json.dump({"boot": boot_time(), "t": time.time()}, f)
    except Exception as e:
        log("종료 표시 쓰기 오류", repr(e))
    view_kill()
    prio_restore()
    tray_del()
    os._exit(0)


TRAY_ACT = {1: tray_reconnect, 2: tray_quit}


def tray_tip():
    v = VERSION.split(".")[-1]
    return ("Moon Viewer %s.%s — %s" % (v[:-2], v[-2:], "연결됨" if TRAY["on"] else "연결 끊김"))[:127]


def tray_nid(hwnd, icon=None, tip=None):
    import ctypes
    from ctypes import wintypes

    class NID(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT), ("uFlags", wintypes.UINT),
                    ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HICON), ("szTip", wintypes.WCHAR * 128),
                    ("dwState", wintypes.DWORD), ("dwStateMask", wintypes.DWORD), ("szInfo", wintypes.WCHAR * 256),
                    ("uVersion", wintypes.UINT), ("szInfoTitle", wintypes.WCHAR * 64), ("dwInfoFlags", wintypes.DWORD),
                    ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", wintypes.HICON)]
    n = NID()
    n.cbSize, n.hWnd, n.uID = ctypes.sizeof(NID), hwnd, 1
    n.uFlags = 0
    if icon is not None:
        n.uFlags |= 0x1 | 0x2                              # NIF_MESSAGE | NIF_ICON
        n.uCallbackMessage, n.hIcon = 0x8001, icon         # WM_APP+1
    if tip is not None:
        n.uFlags |= 0x4                                    # NIF_TIP
        n.szTip = tip
    return n


def tray_del():
    import ctypes
    if TRAY["hwnd"]:
        try:
            ctypes.windll.shell32.Shell_NotifyIconW(2, ctypes.byref(tray_nid(TRAY["hwnd"])))   # NIM_DELETE
        except Exception:
            pass


def tray_run():
    """시계 옆 알림 영역(^ 칸)에 문뷰 아이콘 — 오른쪽(또는 왼쪽) 누르면 재접속 · 종료 (12-17 사용자: 강제로 끌 수 있게).
    로그온 작업은 작업 표시줄보다 먼저 켜질 수 있어 5초마다 다시 올려 보고, 탐색기가 다시 켜지면(TaskbarCreated) 다시 올린다."""
    import ctypes
    from ctypes import wintypes
    u, k, sh = ctypes.windll.user32, ctypes.windll.kernel32, ctypes.windll.shell32
    LRES = ctypes.c_ssize_t
    WNDPROC = ctypes.WINFUNCTYPE(LRES, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    u.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    u.DefWindowProcW.restype = LRES
    u.CreateWindowExW.restype = wintypes.HWND
    u.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int, ctypes.c_int,
                                  ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
    u.LoadImageW.restype = wintypes.HANDLE
    u.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
    u.LoadIconW.restype = wintypes.HICON
    u.LoadIconW.argtypes = [wintypes.HINSTANCE, ctypes.c_void_p]
    u.CreatePopupMenu.restype = wintypes.HMENU
    u.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
    u.TrackPopupMenu.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND, ctypes.c_void_p]
    u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    u.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p]
    u.KillTimer.argtypes = [wintypes.HWND, ctypes.c_size_t]
    sh.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.c_void_p]
    k.GetModuleHandleW.restype = wintypes.HMODULE
    hinst = k.GetModuleHandleW(None)
    sm = u.GetSystemMetrics(49)                            # SM_CXSMICON
    icon = u.LoadImageW(None, ico_path(), 1, sm, sm, 0x10) or u.LoadIconW(None, ctypes.c_void_p(32512))   # 파일 · 없으면 기본
    TB = u.RegisterWindowMessageW("TaskbarCreated")
    st = {"added": False, "tip": "", "busy": False}

    def add(hwnd):
        tip = tray_tip()
        ok = bool(sh.Shell_NotifyIconW(0, ctypes.byref(tray_nid(hwnd, icon, tip))))   # NIM_ADD
        if not ok:                                         # 이미 있으면 (탐색기가 기억) 고치기
            ok = bool(sh.Shell_NotifyIconW(1, ctypes.byref(tray_nid(hwnd, icon, tip))))
        if ok and not st["added"]:
            log("알림 영역 아이콘 올림")
        st["added"], st["tip"] = ok, tip
        return ok

    def menu(hwnd):
        if st["busy"]:
            return
        st["busy"] = True
        try:
            m = u.CreatePopupMenu()
            u.AppendMenuW(m, 0x1, 0, tray_tip())               # MF_GRAYED — 상태 글
            u.AppendMenuW(m, 0x800, 0, None)                 # MF_SEPARATOR
            u.AppendMenuW(m, 0, 1, "재접속")
            u.AppendMenuW(m, 0, 2, "종료")
            pt = wintypes.POINT()
            u.GetCursorPos(ctypes.byref(pt))
            u.SetForegroundWindow(hwnd)                    # 이걸 해야 바깥을 누르면 메뉴가 닫힌다
            c = u.TrackPopupMenu(m, 0x100 | 0x80 | 0x2, pt.x, pt.y, 0, hwnd, None)   # RETURNCMD · NONOTIFY · RIGHTBUTTON
            u.PostMessageW(hwnd, 0, 0, 0)
            u.DestroyMenu(m)
            if c in TRAY_ACT:
                TRAY_ACT[c]()
        except Exception as e:
            log("알림 영역 메뉴 오류", repr(e)[:160])
        finally:
            st["busy"] = False

    def proc(hwnd, msg, wp, lp):
        try:
            if msg == 0x8001 and (lp & 0xFFFF) in (0x202, 0x205):   # 왼쪽·오른쪽 떼기
                menu(hwnd)
                return 0
            if msg == 0x111 and (wp & 0xFFFF) in TRAY_ACT:          # WM_COMMAND (시험용)
                TRAY_ACT[wp & 0xFFFF]()
                return 0
            if msg == 0x113:                                         # WM_TIMER — 못 올렸으면 다시 · 글 바뀌면 고치기
                if not st["added"]:
                    add(hwnd)
                elif tray_tip() != st["tip"]:
                    st["tip"] = tray_tip()
                    sh.Shell_NotifyIconW(1, ctypes.byref(tray_nid(hwnd, None, st["tip"])))
                return 0
            if TB and msg == TB:                                     # 탐색기가 다시 켜짐
                st["added"] = False
                add(hwnd)
                return 0
        except Exception as e:
            log("알림 영역 오류", repr(e)[:160])
        return u.DefWindowProcW(hwnd, msg, wp, lp)

    cb = WNDPROC(proc)
    TRAY["cb"] = cb                                        # 콜백이 지워지지 않게

    class WC(ctypes.Structure):
        _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                    ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON), ("hCursor", wintypes.HANDLE),
                    ("hbrBackground", wintypes.HBRUSH), ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]
    wc = WC()
    wc.lpfnWndProc, wc.hInstance, wc.lpszClassName = cb, hinst, "MoonViewTray"
    u.RegisterClassW(ctypes.byref(wc))
    hwnd = u.CreateWindowExW(0, "MoonViewTray", "Moon Viewer", 0x80000000, 0, 0, 0, 0, None, None, hinst, None)   # WS_POPUP, 보이지 않음
    if not hwnd:
        log("알림 영역 창 만들기 실패", k.GetLastError())
        return
    TRAY["hwnd"] = hwnd
    add(hwnd)
    u.SetTimer(hwnd, 1, 5000, None)
    msg = wintypes.MSG()
    while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        u.TranslateMessage(ctypes.byref(msg))
        u.DispatchMessageW(ctypes.byref(msg))


def hub_watch(cfg):
    """이 PC 가 중계면(시작 프로그램에 MoonViewHub) 중계가 꺼져 있을 때 다시 켠다 — 로그인할 때 한 번만 켜져서,
    꺼지면(12-16 23:10 오류 기록 없이) 22대가 모두 나간 채로 있었다."""
    import winreg, subprocess
    port, down = int(cfg.get("port") or 47800), 0.0
    while True:
        time.sleep(10)
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as kk:
                cmd = winreg.QueryValueEx(kk, "MoonViewHub")[0]
        except OSError:
            continue
        try:
            if any(st_ == 2 and lp == port for st_, la, lp, ra, rp in tcp_table()):
                down = 0.0
                continue
            down = down or time.time()
            if time.time() - down >= 20:
                log("중계가 꺼져 있음 — 다시 켬")
                subprocess.Popen(cmd, cwd=HERE, creationflags=0x00000008 | 0x00000200, close_fds=True)
                down = 0.0
                time.sleep(30)
        except Exception as e:
            log("중계 지키기 오류", repr(e)[:120])


def acct_exposed(cfg):
    """이 PC 가 바둑판에 뜨는지. 계정 PC 는 Client 를 깐 PC 만 — Manager 만 깐 PC 는 보고 조종만 한다
    (12-15 사용자: '메인만 받으면 바둑판에 노출되면 안 된다, 둘 다 받으면 노출'). 계정 없는 옛 방식은 그대로."""
    if cfg.get("agent_off"):
        return False
    if not cfg.get("acct_tok"):
        return True
    return cfg.get("acct_role") != "manager" or bool(cfg.get("client_inst"))


def run_agent(cfg):
    from PIL import ImageGrab
    if not acct_exposed(cfg):                              # 바둑판에서 뺀 PC · Manager 만 깐 PC — 화면 보내기를 켜지 않는다
        return
    if not is_system() and agent_off_now():                # 알림 영역 '종료' 로 꺼 둠 (다시 부팅하면 풀림)
        return
    if not agent_one():                                    # 2분마다 깨우는 로그온 작업 — 살아 있으면 조용히 끝
        return
    if is_system():
        IS_SYS[0] = True
        log("로그인 화면용 수신 시작 (SYSTEM)", VERSION)
        threading.Thread(target=sys_agent_watch, daemon=True).start()
    else:
        threading.Thread(target=lambda: (agent_logon_task(), guard_install(), check_lnk()), daemon=True).start()
        threading.Thread(target=frl_watch, daemon=True).start()
        threading.Thread(target=hub_watch, args=(cfg,), daemon=True).start()
        threading.Thread(target=tray_run, daemon=True).start()   # 시계 옆 알림 영역 아이콘 (재접속 · 종료)
    try:
        SUN_QUIET[0] = sunshine_off(cfg)
        if SUN_QUIET[0].startswith(("PyAV", "다시")):        # 고화질을 쓰는 PC 만 알림 끄기 (꺼 둔 Sunshine 을 다시 켜지 않게)
            SUN_QUIET[0] += " · 알림 " + sunshine_quiet()
    except Exception as e:
        SUN_QUIET[0] = "오류 %r" % e
    if not is_system():
        try:
            SUN_QUIET[0] += " · " + minmax_anim(cfg)
        except Exception as e:
            SUN_QUIET[0] += " · 창 움직임 오류 %r" % e
    log("Sunshine", SUN_QUIET[0])
    def pace():
        try:
            log("보내기 속도 상한", tailscale_pace(cfg))
        except Exception as e:
            log("보내기 속도 상한 오류", repr(e))
    threading.Thread(target=pace, daemon=True).start()
    threading.Thread(target=migrate_watch, args=(cfg,), daemon=True).start()   # 문뷰 서버 망으로 이사 (12-14)

    def av_prep():                                         # TCP 화면용 PyAV 를 미리 — 깔려 있으면 바로 불러 둔다 (첫 화면이 빨리 뜨게)
        try:
            import av  # noqa: F401
            AV_OK[0] = True
        except ImportError as e:
            if not av_blocked(e):
                time.sleep(secrets.randbelow(90))          # 없으면 깔기 — 22대가 한꺼번에 받지 않게 조금씩 늦춰서
                ensure_av()
        if not ff_path():                                  # 그래픽카드 직접 압축용 ffmpeg — 중계 PC 에서 (0~4분 늦춰서, 실패하면 10분 뒤 다시)
            time.sleep(secrets.randbelow(240))
            while not ensure_ff(cfg):
                time.sleep(600)
    threading.Thread(target=av_prep, daemon=True).start()
    def boost_loop():                                      # 송출 우선순위 — 서비스가 다시 켜져도 30초 안에 다시 높임
        while True:
            try:
                r = sunshine_boost()
                if r != SUN_BOOST[0]:
                    log("Sunshine 우선순위", r)
                SUN_BOOST[0] = r
            except Exception as e:
                SUN_BOOST[0] = "오류 %r" % e
            time.sleep(30)
    threading.Thread(target=boost_loop, daemon=True).start()
    try:                                                   # 지난번에 바꿔 둔 채 꺼졌으면 (업데이트 등) 원래대로
        with open(PRIO_PATH) as fp:
            for pid in json.load(fp):
                set_prio(int(pid), 0x20)
        os.remove(PRIO_PATH)
        log("게임 클라 우선순위 원래대로")
    except Exception:
        pass
    gp = {}
    while True:
        s = None
        try:
            s = socket.create_connection((cfg["hub"], cfg["port"]), timeout=10)
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            s.settimeout(20)
            send_msg(s, T_HELLO, hello(cfg, "agent"))
            log("중계에 붙음", cfg["hub"], cfg["port"])
            TRAY["on"] = True
            import queue
            slk = threading.Lock()                         # 파일 일꾼과 함께 쓰는 보내기 자물쇠
            focus = {"w": 0, "ev": threading.Event(), "alive": True, "crop": False, "rect": None,
                     "fq": queue.Queue(), "cfg": cfg}
            AG_FOCUS[0] = focus                            # UDP 직통으로 온 조작이 쓴다
            threading.Thread(target=agent_reader, args=(s, focus), daemon=True).start()
            threading.Thread(target=agent_files, args=(s, focus, slk, focus["fq"]), daemon=True).start()

            def ss(t, p=b""):
                with slk:
                    send_msg(s, t, p)
            threading.Thread(target=agent_clip_watch, args=(ss, focus), daemon=True).start()
            shots ={"cv": threading.Condition(), "img": None, "t": 0.0}
            threading.Thread(target=agent_grabber, args=(focus, shots), daemon=True).start()
            import ctypes
            last, last_t, next_thumb, last_big, big_was, used_t = None, 0.0, 0.0, None, 0, 0.0
            try:                                           # 중계가 이 PC 에서 도는지 (중계 주소가 이 PC 주소) — 집 PC
                with socket.socket() as s_:
                    s_.bind((cfg["hub"], 0))
                hub_here = True
            except Exception:
                hub_here = False
            stat_prev, stat_t = {}, 0.0
            cur_cache, cur_t = {}, 0.0
            agent_stats(stat_prev)                         # CPU 는 두 번 재야 나온다 — 첫 번은 바탕
            while focus["alive"]:
                t0 = time.time()
                try:
                    game_prio(gp, (bool(focus.get("moon")) or (hub_here and cfg.get("local_prio", True)))   # 집 PC: 직접 만지는 클라 먼저 · 뒤 클라 양보 (12-13 사용자 승인)
                              and cfg.get("game_prio", True) and not VID_NOPRIO[0], local=hub_here and not focus.get("moon"))
                except Exception as e:
                    log("게임 클라 우선순위 오류", repr(e))
                if t0 - stat_t >= (3 if focus.get("moon") else 5):   # [메인 리스트] 용 상태 — 5초마다 (고화질로 보는 중엔 3초, 그래픽카드까지)
                    stat_t = t0
                    try:
                        d0 = agent_stats(stat_prev)
                        d0["av"] = 1 if AV_OK[0] or ff_path() else 0    # TCP 화면을 보낼 수 있는지 (PyAV 깔림) — 바둑판이 보고 고른다
                        if t0 - stat_prev.setdefault("gpa_t", t0 - 270) >= 300:   # 5분에 한 번: 그래픽 메모리 누가 먹나 (모든 PC, 재기 CPU 0.2초 — 12-21 부하 조사)
                            stat_prev["gpa_t"] = t0
                            try:
                                gm = gpu_mem() or {}
                                d0.update(gm_ded=gm.get("ded"), gm_shr=gm.get("shr"), gpm=gpu_proc_mem(8))
                            except Exception:
                                pass
                        if focus.get("moon"):
                            d0.update(top=top_procs(stat_prev), sp=SUN_BOOST[0])
                            try:                           # 그래픽 메모리가 넘쳐 컴퓨터 램을 빌려 쓰는지 (넘치면 게임·찍기 모두 멈칫)
                                gm = gpu_mem() or {}
                                d0.update(gm_ded=gm.get("ded"), gm_shr=gm.get("shr"))
                                if t0 - stat_prev.get("gpm_t", 0) >= 15:
                                    stat_prev["gpm_t"] = t0
                                    d0["gpm"] = gpu_proc_mem()
                            except Exception:
                                pass
                            if t0 - stat_prev.get("gpu_t", 0) >= 60:   # nvidia-smi 는 1분에 한 번만 — 띄울 때마다 그래픽 드라이버를 붙잡아 게임이 멈칫할 수 있다
                                stat_prev["gpu_t"] = t0
                                d0.update(gpu_stats())
                        ss(T_STAT, json.dumps(d0).encode("utf-8"))
                    except OSError:
                        raise
                    except Exception:
                        pass
                big_w = focus["w"]
                if big_w != big_was:                       # 새로 크게 보기 시작 → 첫 장은 무조건 보낸다
                    big_was, last_big = big_w, None
                    cur_cache.clear()                      # 마우스 모양도 처음부터 다시
                if big_w and t0 - cur_t >= 0.05:           # 크게 보는 중 — 마우스 모양이 바뀌면 보낸다
                    cur_t = t0
                    try:
                        c = cursor_shape(cur_cache)
                        if c is not None:
                            ss(T_CUR, c)
                    except OSError:
                        raise
                    except Exception:
                        pass
                shot = None
                if big_w:                                  # 누가 크게 보는 중 — 찍는 일은 따로 돌고, 여기선 새 장을 압축해 보낸다
                    with shots["cv"]:
                        if shots["t"] <= used_t:
                            shots["cv"].wait(0.5)
                        img, t_img = shots["img"], shots["t"]
                    if img is not None and t_img > used_t:
                        used_t, shot = t_img, img
                        data = to_jpeg(shot, min(big_w, shot.width), BIG_Q)
                        if data != last_big:
                            ss(T_BIG, data)
                            last_big = data
                if shot is None and t0 >= next_thumb and not (focus.get("moon") and not big_w):   # 고화질로 보는 중엔 온 화면 찍기 안 함 (찍을 때마다 게임 화면이 잠깐 멈춤 — 30초마다 툭)
                    try:                      # 줄이면서 찍기 — 4K 를 통째로 찍으면 73~107ms 동안 화면 갱신이 멈춰 게임이 툭툭 끊겼다 (12-13 집 PC 잼, 줄여 찍기는 30~45ms)
                        k_ = ctypes.windll.user32
                        k_.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
                        old_ = k_.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
                        try:
                            shot = grab_thumb(int(cfg["thumb_w"]), cfg.get("dx_grab", True)).convert("RGB")
                        finally:
                            k_.SetThreadDpiAwarenessContext(ctypes.c_void_p(old_))
                    except Exception:
                        pass                  # 잠금 화면 등 — 못 찍으면 살아있다는 신호만
                if t0 >= next_thumb:
                    mon = focus.get("mon") or (0, 0)       # 바둑판 [모니터링 화면 설정] 이 있으면 그 값
                    next_thumb = t0 + (mon[0] / 1000 if mon[0] else float(cfg["thumb_sec"]))
                    if hub_here:                           # 중계·바둑판이 도는 집 PC — 칸 그림은 30초에 한 번만 (사장님이 직접 게임하는 PC 라 찍기 멈칫이 그대로 보인다)
                        next_thumb = max(next_thumb, t0 + 30)
                    if focus.get("moon") and not big_w:    # 고화질로 보는 중 — 찍지 않고 살아있다는 신호만
                        next_thumb = t0 + 5
                    data = to_jpeg(shot, int(cfg["thumb_w"]), mon[1] or int(cfg["thumb_q"])) if shot else None
                    if data and (data != last or t0 - last_t > 10):
                        ss(T_THUMB, data)
                        last, last_t = data, t0
                    elif t0 - last_t > 10:
                        ss(T_PING)
                        last_t = t0
                if not big_w:                              # 크게 보는 중엔 새 장이 오는 대로 바로 (위에서 기다림)
                    focus["ev"].wait(max(0.03, min(next_thumb, stat_t + 5, t0 + 1 if focus.get("moon") or hub_here else 1e18) - time.time()))   # 보는 중·집 PC 는 1초마다 (앞 클라 바뀜 확인)
                    focus["ev"].clear()
            raise ConnectionError("중계가 끊음")
        except Exception as e:
            log("중계와 끊김 — 5초 뒤 다시", repr(e))
            TRAY["on"] = False
        finally:
            try:
                game_prio(gp, False)                       # 끊기면 게임 클라 우선순위 원래대로
            except Exception:
                pass
            try:
                if s:
                    s.close()
            except Exception:
                pass
        time.sleep(5)


# ───────────────────────── 단축키 (리모트티처럼) ─────────────────────────
# 키 = [가상키 번호, 조합(1 Ctrl · 2 Shift · 4 Alt), 보이는 이름]. 바둑판·1:1 창(일반 창·Moonlight) 어디서든 같다.
HOTKEYS = [("open", "1:1 제어창 열기 (고른 PC)", [0xC0, 0, "`"]),
           ("close", "1:1 제어창 닫기", [0xC0, 0, "`"]),
           ("prev", "1:1 제어창 컴퓨터 이전 이동", [0x76, 0, "F7"]),
           ("next", "1:1 제어창 컴퓨터 다음 이동", [0x77, 0, "F8"]),
           ("first", "1:1 제어창 컴퓨터 처음 이동", [0x24, 3, "Ctrl+Shift+Home"]),
           ("max", "1:1 제어창 화면 크기 변경 (최대화, 일반)", [0xC0, 1, "Ctrl+`"]),
           ("zoom", "1:1 제어창 클라 하나만 ↔ 전체 (일반 창)", None),
           ("mouse", "1:1 제어창 마우스 꺼내기 / 넣기 (Moonlight)", None),
           ("minimize", "1:1 제어창 작업표시줄로 내리기", None),
           ("board", "바둑판 복귀 (내려 둔 바둑판 다시 띄우기)", [0xC0, 0, "`"]),
           ("reopen", "1:1 화면 복구 (마지막에 보던 1:1 다시 열기)", [0xC0, 2, "Shift+`"]),
           ("file", "싱글 파일 전송 (이 PC ↔ 그 PC 파일 주고받기)", [0x53, 1, "Ctrl+S"])]
OLD_KEYS = {"quit": "close", "window": "max", "minimize": "minimize", "mouse": "mouse", "zoom": "zoom"}
MOD_KEYS = {0x10, 0x11, 0x12, 0x5B, 0x5C, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0xE5, 0x15, 0x19}
KEY_NAMES = {0xC0: "`", 0x24: "Home", 0x23: "End", 0x21: "PageUp", 0x22: "PageDown", 0x2D: "Insert",
             0x2E: "Delete", 0x25: "←", 0x26: "↑", 0x27: "→", 0x28: "↓", 0x20: "Space", 0x09: "Tab",
             0x0D: "Enter", 0x1B: "Esc", 0x13: "Pause", 0x91: "ScrollLock", 0x08: "Backspace", 0x14: "CapsLock",
             0x2C: "PrintScreen", 0x6A: "Num*", 0x6B: "Num+", 0x6D: "Num-", 0x6E: "Num.", 0x6F: "Num/",
             0xBA: ";", 0xBB: "=", 0xBC: ",", 0xBD: "-", 0xBE: ".", 0xBF: "/", 0xDB: "[", 0xDC: "\\", 0xDD: "]",
             0xDE: "'"}


def hk_name(vk, mods):
    if 0x70 <= vk <= 0x87:
        n = "F%d" % (vk - 0x6F)
    elif 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
        n = chr(vk)
    elif 0x60 <= vk <= 0x69:
        n = "Num%d" % (vk - 0x60)
    else:
        n = KEY_NAMES.get(vk, "키%d" % vk)
    return "".join(m for b, m in ((1, "Ctrl+"), (2, "Shift+"), (4, "Alt+")) if mods & b) + n


def hk_load(cfg):
    """{동작: {"k": [vk, 조합, 이름] 또는 None, "use": 켬}} — 없으면 리모트티와 같은 기본값 (옛 [키 설정] 은 옮겨 온다)."""
    saved = cfg.get("hotkeys")
    hk = {}
    for act, _, dflt in HOTKEYS:
        v = (saved or {}).get(act) if isinstance(saved, dict) else None
        if isinstance(v, dict) and (v.get("k") is None or (isinstance(v["k"], list) and len(v["k"]) == 3)):
            hk[act] = {"k": v.get("k"), "use": bool(v.get("use", True))}
        else:
            hk[act] = {"k": list(dflt) if dflt else None, "use": True}
    if saved is None:                                      # 옛 [키 설정] 에서 정해 둔 키
        for old, v in (cfg.get("keys") or {}).items():
            if v and OLD_KEYS.get(old) in hk:
                hk[OLD_KEYS[old]]["k"] = [int(v[0]), 0, hk_name(int(v[0]), 0)]
    return hk


def hk_find(hk, vk, mods):
    return [a for a, v in hk.items() if v["use"] and v["k"] and v["k"][0] == vk and v["k"][1] == mods]


def cur_mods():
    import ctypes
    g = ctypes.windll.user32.GetAsyncKeyState
    return (1 if g(0x11) & 0x8000 else 0) | (2 if g(0x10) & 0x8000 else 0) | (4 if g(0x12) & 0x8000 else 0)


def no_ime(w):
    """이 창에서는 내 PC 한글 입력기를 끈다 — 켜져 있으면 한글 상태에서 누른 키가 전부 'IME 처리 중'(0xE5)으로 와서
    그 PC 로 글자가 안 갔다 (12-13 사용자: 큰 창에서 한글이 안 쳐짐). 끄면 한/영(0x15)·글자 키가 그대로 와서
    그 PC 의 한글 입력기가 받아 조합한다."""
    try:
        import ctypes
        from ctypes import wintypes
        imm = ctypes.windll.imm32
        imm.ImmAssociateContextEx.argtypes = [wintypes.HWND, ctypes.c_void_p, wintypes.DWORD]
        w.update_idletasks()
        for h in {int(w.wm_frame(), 16), w.winfo_id()}:
            imm.ImmAssociateContextEx(h, None, 0x0001)     # IACE_CHILDREN — 안쪽 그림 칸까지
    except Exception as e:
        log("큰 창 입력기 끄기 실패", repr(e)[:120])


class MoonKeys:
    """Moonlight 가 맨 앞 창일 때만, 단축키를 먹고 (Moonlight 로 안 보내고) 바둑판이 처리하게 줄을 세운다."""

    def __init__(self, hk, off=False):
        import collections
        self.hk, self.off, self.held, self.q = {}, False, set(), collections.deque()
        self.board, self.bq = 0, collections.deque()      # 바둑판 창 · 바둑판 위에서 누른 '열기' 키 (` = 바둑판 최소화)
        self.close_t, self.up_cb = 0.0, None              # 키로 1:1 창을 닫은 시각 (` 두 번 = 닫고 바둑판 내리기) · 키를 뗄 때 알릴 곳
        self.hidden, self.rq = False, collections.deque()  # 키로 바둑판을 내렸는지 · 다시 띄우기 키 (` 세 번째 = 바둑판 다시, 12-15)
        self.big_open = False                              # 1:1 일반 창이 열려 있는지 (바둑판 일꾼이 알려 줌)
        self.set(hk, off)

    def set(self, hk, off=False):
        self.hk, self.off = hk, off

    @staticmethod
    def proc_name(pid):
        """살아 있는 프로그램의 실행파일 이름(소문자). 없거나 끝났으면 ""."""
        import ctypes
        from ctypes import wintypes
        k = ctypes.windll.kernel32
        hp = k.OpenProcess(0x1000, False, int(pid))
        if not hp:
            return ""
        buf, n, code = ctypes.create_unicode_buffer(512), wintypes.DWORD(512), wintypes.DWORD()
        ok = k.QueryFullProcessImageNameW(hp, 0, buf, ctypes.byref(n))
        alive = k.GetExitCodeProcess(hp, ctypes.byref(code)) and code.value == 259     # STILL_ACTIVE
        k.CloseHandle(hp)
        return buf.value.rsplit("\\", 1)[-1].lower() if ok and alive else ""

    @staticmethod
    def moonlight_in_front():
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
        return "moonlight" in MoonKeys.proc_name(pid.value)

    @staticmethod
    def windows(pid):
        """그 프로그램의 보이는 창들 [(창, 종류이름)] — 화면 전송 창(SDL)이 앞에 온다."""
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        found = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def each(h, _):
            p = wintypes.DWORD()
            u.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value == pid and u.IsWindowVisible(h) and u.GetWindowTextLengthW(h) > 0:
                buf = ctypes.create_unicode_buffer(128)
                u.GetClassNameW(h, buf, 128)
                found.append((h, buf.value))
            return True

        u.EnumWindows(each, 0)
        return sorted(found, key=lambda x: not x[1].startswith("SDL"))

    @staticmethod
    def stream_window(pid):
        """Moonlight 가 실제 화면을 받기 시작했으면 그 창 (SDL 창), 아니면 None."""
        return next((h for h, c in MoonKeys.windows(pid) if c.startswith("SDL")), None)

    @staticmethod
    def no_anim(h):
        """그 창의 내리기·올리기 움직임을 끈다 — 다른 PC 로 넘어갈 때 끌어오는 느낌 없이 바로 (리모트티처럼)."""
        import ctypes
        try:
            v = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(h), 3, ctypes.byref(v), 4)   # TRANSITIONS_FORCEDISABLED
        except Exception:
            pass

    @staticmethod
    def force_front(h):
        """창을 맨 앞으로 — 다른 프로그램(Moonlight 등)이 앞에 있어도 (윈도우가 막지 않게 입력을 잠깐 붙여서)."""
        import ctypes
        u, k = ctypes.windll.user32, ctypes.windll.kernel32
        fg = u.GetForegroundWindow()
        ft, me = u.GetWindowThreadProcessId(fg, None) if fg else 0, k.GetCurrentThreadId()
        if ft and ft != me:
            u.AttachThreadInput(me, ft, True)
        try:
            u.BringWindowToTop(h)
            u.SetForegroundWindow(h)
        finally:
            if ft and ft != me:
                u.AttachThreadInput(me, ft, False)

    @staticmethod
    def bring_front(pid):
        """그 프로그램의 창을 (내려가 있으면 올려서) 맨 앞으로. 창이 없으면 False."""
        import ctypes
        u = ctypes.windll.user32
        for h, _ in MoonKeys.windows(pid):
            MoonKeys.no_anim(h)
            if u.IsIconic(h):
                u.ShowWindow(h, 9)                         # SW_RESTORE
            MoonKeys.force_front(h)
            return True
        return False

    @staticmethod
    def send(letter):
        import ctypes
        u = ctypes.windll.user32
        seq = [0x11, 0x12, 0x10, letter]                   # Ctrl, Alt, Shift, 글자
        for vk in seq:
            u.keybd_event(vk, u.MapVirtualKeyW(vk, 0), 0, 0)
        time.sleep(0.03)
        for vk in reversed(seq):
            u.keybd_event(vk, u.MapVirtualKeyW(vk, 0), 2, 0)

    def on_key(self, vk, down, in_front):
        """True 면 그 키를 먹는다 (Moonlight 로 안 간다)."""
        if not down:
            if self.up_cb:                                 # 진짜로 뗀 것을 바둑판에 — 1:1 창이 닫히며 그 창이 '뗌'을 못 받아 다음 ` 가 무시되던 것 (12-14)
                try:
                    self.up_cb(vk)
                except Exception:
                    pass
            if vk in self.held:
                self.held.discard(vk)
                return True
            return False
        if vk in self.held:                                # 꾹 누르고 있는 동안 반복 입력 — 먹기만
            return True
        if self.off or vk in MOD_KEYS:
            return False
        acts = hk_find(self.hk, vk, cur_mods())
        if acts and in_front():
            self.held.add(vk)
            self.q.append(acts)
            return True
        if acts and "open" in acts and (self.over_board() or self.just_closed()):   # 마우스가 (보이는) 바둑판 위, 또는 방금 ` 로 1:1 창을 닫음 — 바둑판 최소화
            self.held.add(vk)
            self.bq.append(1)
            return True
        if acts and "board" in acts and self.board_iconic():   # [바둑판 복귀] 내려 둔 바둑판 — 다른 프로그램을 보는 중이어도 다시 띄운다
            self.held.add(vk)
            self.rq.append("board")
            return True
        if acts and "reopen" in acts and not self.big_open and (self.board_iconic() or self.board_front()):   # [1:1 화면 복구] 1:1 이 닫혀 있고 바둑판이 앞이거나 내려 둔 때만 (다른 프로그램에서 치는 ~ 는 그대로)
            self.held.add(vk)
            self.rq.append("reopen")
            return True
        return False

    def board_front(self):
        import ctypes
        try:
            return bool(self.board) and ctypes.windll.user32.GetForegroundWindow() == self.board
        except Exception:
            return False

    def board_iconic(self):
        import ctypes
        try:
            return bool(self.board) and bool(ctypes.windll.user32.IsIconic(ctypes.c_void_p(self.board)))
        except Exception:
            return False

    def just_closed(self):
        """방금(1.5초 안) 키로 1:1 창을 닫았고 바둑판이 떠 있음 — ` 두 번이면 마우스가 다른 모니터에 있어도 바둑판까지 내린다
        (12-14 회사 모니터 2개: 큰 창을 닫으면 마우스가 바둑판 밖이라 두 번째 ` 가 먹지 않았다)."""
        import ctypes
        if not self.board or time.time() - self.close_t > 1.5:
            return False
        try:
            return not ctypes.windll.user32.IsIconic(ctypes.c_void_p(self.board))
        except Exception:
            return False

    def over_board(self):
        import ctypes
        from ctypes import wintypes
        if not self.board:
            return False
        u = getattr(self, "_u", None)
        if u is None:                                      # 따로 불러 다른 곳의 argtypes 와 안 섞이게
            u = self._u = ctypes.WinDLL("user32")
            u.WindowFromPoint.argtypes, u.WindowFromPoint.restype = [wintypes.POINT], ctypes.c_void_p
            u.GetAncestor.argtypes, u.GetAncestor.restype = [ctypes.c_void_p, ctypes.c_uint], ctypes.c_void_p
            u.IsIconic.argtypes = [ctypes.c_void_p]
        pt = wintypes.POINT()
        if not u.GetCursorPos(ctypes.byref(pt)):
            return False
        h = u.WindowFromPoint(pt)
        return bool(h) and (u.GetAncestor(h, 2) or 0) == self.board and not u.IsIconic(self.board)

    def start(self):
        threading.Thread(target=self._hook_loop, daemon=True).start()

    def _hook_loop(self):
        import ctypes
        from ctypes import wintypes
        u, k = ctypes.windll.user32, ctypes.windll.kernel32
        LRESULT = ctypes.c_ssize_t
        HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

        class KB(ctypes.Structure):
            _fields_ = [("vk", wintypes.DWORD), ("scan", wintypes.DWORD), ("flags", wintypes.DWORD),
                        ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]

        u.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
        u.CallNextHookEx.restype = LRESULT
        u.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
        u.SetWindowsHookExW.restype = wintypes.HHOOK
        k.GetModuleHandleW.restype = wintypes.HMODULE

        def proc(code, wp, lp):
            try:
                if code == 0 and self.hk:
                    kb = ctypes.cast(lp, ctypes.POINTER(KB)).contents
                    if not kb.flags & 0x10 or kb.extra == 0x4D56:   # 내가 보낸 키(injected)는 그대로 통과 (0x4D56 표시는 단축키 시험용)
                        if self.on_key(kb.vk, wp in (0x100, 0x104), self.moonlight_in_front):
                            return 1
            except Exception:
                pass
            return u.CallNextHookEx(None, code, wp, lp)

        self._proc = HOOKPROC(proc)                        # 지워지지 않게 잡아둔다
        if not u.SetWindowsHookExW(13, self._proc, k.GetModuleHandleW(None), 0):
            log("키 바꾸기 시작 실패")
            return
        msg = wintypes.MSG()
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            pass


SPOT_N, SPOT_GAP_MIN, SPOT_GAP_MAX = 15, 0.3, 5.0     # 자리 단추 칸 수 (12-20 10 → 15) · 자리 사이 기다림(초) 한도
SPOT_CMD_VER = "20261210.197"                         # 게임 PC 가 재시작·리니지M 종료 명령을 아는 버전


SPOT_CMD = {"reboot": "재시작", "gamequit": "리니지M 종료"}   # 누르기가 아닌 칸 — 게임 PC 가 명령으로 한다


def spot_norm(raw):
    """moonview.json 의 자리 단추 15칸 — 누르기 칸 {name, steps:[[x, y, 단추, 앞 자리와의 초], ...]},
    명령 칸 {name, cmd: reboot|gamequit}, 빈칸 None. 처음(저장 없음)엔 모두 빈칸 — 쓰는 사람이 직접 채운다 (12-21 사용자). 망가진 칸은 빈칸으로."""
    out = []
    for s in (raw if isinstance(raw, list) else [])[:SPOT_N]:
        try:
            pcs = s.get("pcs")                             # 이 단추가 누를 PC (아이디 목록) — 없으면 기본: 집 메인 PC(1번)·이 PC 빼고 모두 (12-20)
            pcs = {"pcs": sorted({str(x)[:64] for x in pcs})[:200]} if isinstance(pcs, list) else {}
            if s.get("cmd") in SPOT_CMD:
                out.append(dict({"name": str(s.get("name") or SPOT_CMD[s["cmd"]])[:20], "cmd": s["cmd"]}, **pcs))
                continue
            steps = [[round(min(1.0, max(0.0, float(x))), 5), round(min(1.0, max(0.0, float(y))), 5),
                      int(b) if int(b) in (1, 2, 3) else 1, round(min(SPOT_GAP_MAX, max(0.0, float(g))), 2)]
                     for x, y, b, g in s["steps"]]
            out.append(dict({"name": str(s.get("name") or "")[:20], "steps": steps}, **pcs) if steps else None)
        except Exception:
            out.append(None)
    return out + [None] * (SPOT_N - len(out))


def spot_move(lst, src, dst):
    """끌어 놓기 — src 칸을 dst 자리로 옮기고 사이 칸들은 한 칸씩 민다 (새 목록)."""
    lst = list(lst)
    if src != dst and 0 <= src < len(lst) and 0 <= dst < len(lst):
        lst.insert(dst, lst.pop(src))
    return lst


def spot_rec_add(rec, x, y, b, now):
    """등록 중 큰 창에서 누른 자리 하나 — 앞 자리와 걸린 시간을 함께 (0.3~5초로 맞춤, 첫 자리는 0)."""
    gap = min(SPOT_GAP_MAX, max(SPOT_GAP_MIN, now - rec["t"])) if rec["steps"] else 0.0
    rec["steps"].append([round(min(1.0, max(0.0, x)), 5), round(min(1.0, max(0.0, y)), 5), b if b in (1, 2, 3) else 1, round(gap, 2)])
    rec["t"] = now


SPOT_SPAN = 8.0           # 자리 단추: PC 마다 0~8초 안 랜덤한 때에 시작 — 다 누르기까지 10초 안 (12-23 사용자 '1분은 길다, 10초 안에 조금씩 랜덤'. 전엔 1~5초 간격 차례로 약 1분)
SPOT_JIT = 0.0012         # 누를 때마다 자리를 화면 비율 ±0.12% 만큼 랜덤으로 비켜 누름 (12-21 — 4K 에서 ±4픽셀, FHD ±2픽셀: 작은 단추도 안 벗어남)


def spot_plan(steps, targets, rnd=None):
    """PC 마다 0~SPOT_SPAN 초 안 랜덤한 때에 시작 — 각 PC 는 등록한 자리들을 등록한 간격대로.
    (시각(초), PC, 누름/뗌) 을 시각 순으로, 그리고 섞은 PC 순서를 돌려준다."""
    import random
    rnd = rnd or random.SystemRandom()
    order = list(targets)
    rnd.shuffle(order)
    plan = []
    for k, tid in enumerate(order):
        t = rnd.uniform(0.0, SPOT_SPAN) if len(order) > 1 else 0.0
        for x, y, b, gap in steps:
            t += gap
            x = min(1.0, max(0.0, x + rnd.uniform(-SPOT_JIT, SPOT_JIT)))    # 같은 점만 누르지 않게 (누름·뗌은 같은 점)
            y = min(1.0, max(0.0, y + rnd.uniform(-SPOT_JIT, SPOT_JIT)))
            plan.append((round(t, 3), k, tid, {"t": "d", "b": b, "x": x, "y": y, "abs": 1}))
            plan.append((round(t + 0.06, 3), k, tid, {"t": "u", "b": b, "x": x, "y": y, "abs": 1}))
    plan.sort(key=lambda p: (p[0], p[1]))
    return [(t, tid, ev) for t, _, tid, ev in plan], order


def spot_play(steps, targets, send, sleep=time.sleep, rnd=None, stop=lambda: False, on_pc=None):
    """자리 단추 실행 — PC 마다 0~8초 안 랜덤한 때에 같은 비율 자리를 누름·뗌. 누른 횟수를 돌려준다.
    stop() 이 참이 되면 거기서 멈춘다 (누른 것은 떼고). on_pc(몇 번째, 전체) = 그 PC 를 누르기 시작할 때."""
    plan, order = spot_plan(steps, targets, rnd)
    n, now, begun, down = 0, 0.0, set(), {}
    for t, tid, ev in plan:
        while t > now:                                     # 기다리면서도 멈춤을 본다
            if stop():
                for (tid_, b_), ev_ in down.items():       # 누른 채 남기지 않게
                    send(tid_, dict(ev_, t="u"))
                return n
            d = min(0.2, t - now)
            sleep(d)
            now += d
        if tid not in begun:
            begun.add(tid)
            if on_pc:
                try:                                       # 진행 표시가 실패해도 누르기는 계속
                    on_pc(len(begun), len(order))
                except Exception:
                    pass
        send(tid, ev)
        if ev["t"] == "d":
            down[(tid, ev["b"])] = ev
        else:
            down.pop((tid, ev["b"]), None)
            n += 1
    return n


CFG_BAK_DIR = os.path.join(HERE, "설정백업")
_BAK = {"t": 0.0}


def cfg_backups():
    """설정 백업 파일들 — 새것부터."""
    try:
        return sorted((os.path.join(CFG_BAK_DIR, f) for f in os.listdir(CFG_BAK_DIR)
                       if f.startswith("moonview_") and f.endswith(".json")), reverse=True)
    except Exception:
        return []


def cfg_backup(force=False):
    """moonview.json 을 바꾸기 전 모습으로 남긴다 — 10분에 한 번, 최근 5개 (12-21: 좌표·자리 단추가 날아갔던 사고 대비).
    망가진 파일·바로 앞 백업과 똑같은 것은 남기지 않는다."""
    if not force and time.time() - _BAK["t"] < 600:
        return
    _BAK["t"] = time.time()
    try:
        with open(CFG_PATH, "rb") as fp:
            raw = fp.read()
        json.loads(raw.decode("utf-8-sig"))
        os.makedirs(CFG_BAK_DIR, exist_ok=True)
        olds = cfg_backups()
        if olds:
            with open(olds[0], "rb") as fp:
                if fp.read() == raw:
                    return
        fn = os.path.join(CFG_BAK_DIR, time.strftime("moonview_%Y%m%d_%H%M%S.json"))
        with open(fn, "wb") as fp:
            fp.write(raw)
        for f in cfg_backups()[5:]:
            os.remove(f)
    except Exception as ex:
        log("설정 백업 실패", repr(ex)[:120])


def save_cfg_items(items):
    """moonview.json 에 이 값들만 얹어 저장 (다른 값은 그대로). 바꾸기 전 모습은 설정백업 폴더에 (10분에 한 번)."""
    cfg_backup()
    try:
        with open(CFG_PATH, encoding="utf-8") as fp:
            data = json.load(fp)
        data.update(items)
        with open(CFG_PATH, "w", encoding="utf-8") as fp:
            json.dump(data, fp, ensure_ascii=False, indent=2)
    except Exception as ex:
        log("설정 저장 실패", repr(ex))


def dpapi(data, protect):
    """윈도우 DPAPI — 이 PC·이 윈도우 계정에서만 풀리는 암호화 (비밀번호를 글자 그대로 저장하지 않으려고)."""
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buf = ctypes.create_string_buffer(data, len(data))
    src, dst = BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), BLOB()
    fn = ctypes.windll.crypt32.CryptProtectData if protect else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(src), None, None, None, None, 0, ctypes.byref(dst)):
        raise OSError("DPAPI 실패")
    try:
        return ctypes.string_at(dst.pbData, dst.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(dst.pbData, ctypes.c_void_p))


# ───────────────────────── 계정 (12-14: 가입·로그인 → 설치 파일 하나로) ─────────────────────────
# 보는 PC: 설치 파일을 그냥 실행 → 로그인 창 → 이 PC 를 계정 망(우리 서버 Headscale)에 붙이고
#          바탕화면에 '조종받는 PC 설치 파일'(= 설치 파일 끝에 계정 비밀값을 붙인 것)을 만든다.
# 조종받는 PC: 그 파일을 실행만 하면 묻는 것 없이 붙는다 (처음 붙은 PC 가 서버 PC 가 된다 — setup.ps1 'acct').
ACCT_SRV = "https://login.moonviewer.kr"
APP_NAME = "MoonView"                                      # 계정 설치 PC 는 main() 에서 Moon Viewer Manager / Client


def app_name(cfg):
    return {"manager": "Moon Viewer Manager", "client": "Moon Viewer Client"}.get(cfg.get("acct_role"), "MoonView")


def restart_agent():
    """이 PC 의 화면 보내기(agent)를 새 설정으로 다시 켠다 (Client 창에서 번호·이름을 바꾼 뒤)."""
    import subprocess
    ps = ("Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object { $_.CommandLine -like '*moonview.py*agent*' } | "
          "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, creationflags=NOWIN, timeout=60)
    pyw = sys.executable.replace("python.exe", "pythonw.exe")
    subprocess.Popen([pyw, os.path.abspath(__file__), "agent"], cwd=HERE, creationflags=NOWIN)


def acct_call(path, body=None, tok=None, srv=None, timeout=15):
    """계정 서버 부르기 → (상태코드, dict). 연결이 안 되면 (0, {"err": …})."""
    import urllib.request, urllib.error
    h = {"Content-Type": "application/json"}
    if tok:
        h["Authorization"] = "Bearer " + tok
    req = urllib.request.Request((srv or ACCT_SRV) + "/mv/" + path, method="GET" if body is None else "POST",
                                 data=None if body is None else json.dumps(body).encode("utf-8"), headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {"err": "서버 오류 %d" % e.code}
    except Exception:
        return 0, {"err": "문뷰 서버에 연결하지 못했습니다 — 인터넷을 확인하세요"}


def acct_tok(cfg):
    """저장해 둔 로그인 (이 PC·이 윈도우 계정에서만 풀림)."""
    try:
        return dpapi(base64.b64decode(cfg["acct_tok"]), False).decode("utf-8") if cfg.get("acct_tok") else ""
    except Exception:
        return ""


def acct_refresh(cfg):
    """로그인해 둔 바둑판: 서버 PC 주소·암호를 계정 서버에서 받아 둔다 (서버 PC 가 바뀌어도 따라간다)."""
    tok = acct_tok(cfg)
    if not tok:
        return False
    c, r = acct_call("hub", tok=tok, srv=cfg.get("acct_srv"), timeout=6)
    h = r.get("hub") if c == 200 else None
    if h and (h["ip"], int(h["port"]), h["token"]) != (cfg.get("hub"), int(cfg.get("port") or 0), cfg.get("token")):
        cfg.update(hub=h["ip"], port=int(h["port"]), token=h["token"])
        save_cfg_items({"hub": h["ip"], "port": int(h["port"]), "token": h["token"]})
        log("계정: 서버 PC 정보 받음", h["ip"])
    return c == 200


SLOT_SYNC = {"last": None}


def acct_sync_slots(cfg, agents):
    """계정 바둑판: 지금 바둑판의 번호·이름을 계정 서버 자리표에 그대로 (바뀐 때만, 뒤에서).
    바둑판에서 번호를 바꿔도 서버엔 옛 번호가 남아 새 PC 에 그 번호를 줄 수 없었다 (12-15 베타)."""
    if not cfg.get("acct_tok"):
        return
    lst = sorted((str(a.get("addr") or ""), int(a.get("no") or 0), str(a.get("name") or "")[:30])
                 for a in agents if str(a.get("addr") or "").startswith("100."))
    if not lst or lst == SLOT_SYNC["last"]:
        return
    SLOT_SYNC["last"] = lst

    def th():
        c, r = acct_call("slots_sync", {"slots": [{"ip": ip, "no": no, "name": nm} for ip, no, nm in lst]},
                         tok=acct_tok(cfg), srv=cfg.get("acct_srv"), timeout=10)
        if c != 200:
            SLOT_SYNC["last"] = None                       # 다음 목록 때 다시
            log("계정: 번호 맞추기 실패", c, str(r.get("err", ""))[:80])
        else:
            log("계정: 번호 맞춤", r.get("n"))
    threading.Thread(target=th, daemon=True).start()


def ts_ctrl():
    """지금 Tailscale 이 붙어 있는 관리 서버 주소 (모르면 빈 글)."""
    try:
        return str(json.loads((ts_run("debug", "prefs").stdout or b"{}").decode("utf-8", "replace")).get("ControlURL") or "")
    except Exception:
        return ""


def ts_join(key, srv):
    """이 PC 를 문뷰 계정 망에 붙인다 — 한 번 쓰는 가입 키로, Tailscale 로그인 없이. → (성공?, 이 PC 주소 또는 까닭)"""
    if not os.path.exists(ts_exe()):
        return False, "Tailscale 이 설치돼 있지 않습니다 — 설치 파일을 다시 실행하세요"
    if ts_ctrl().rstrip("/") == srv.rstrip("/") and tailscale_ip():
        return True, tailscale_ip()
    try:
        r = ts_run("login", "--login-server=" + srv, "--auth-key=" + key, "--unattended", "--timeout=60s", timeout=90)
    except Exception as e:
        return False, "Tailscale 연결 실패 (%r)" % e
    for _ in range(30):
        ip = tailscale_ip()
        if ip and ts_ctrl().rstrip("/") == srv.rstrip("/"):
            return True, ip
        time.sleep(1)
    return False, "Tailscale 연결 실패: " + (r.stderr or r.stdout or b"").decode("utf-8", "replace").strip()[-200:]


MIG_PATH = os.path.join(HERE, "moonview_migrate.json")          # 옛 Tailscale 망 → 문뷰 서버 망 이사 지시 (중계가 파일로 넣는다, 12-14)
MIG_RES = os.path.join(HERE, "moonview_migrate_result.json")


def ts_profiles():
    """Tailscale 프로필 [(번호, 망 이름, 지금 쓰는지)]."""
    r = []
    for ln in (ts_run("switch", "--list").stdout or b"").decode("utf-8", "replace").splitlines()[1:]:
        p = ln.split()
        if len(p) >= 2:
            r.append((p[0], p[1], ln.rstrip().endswith("*")))
    return r


def migrate_watch(cfg):
    """이사 지시 파일을 보고 ① stage: 새 망 프로필을 만들어 주소만 받고 곧바로 옛 망으로 돌아온다
    ② cut: 정한 시각에 새 망으로 바꾸고 새 중계에 붙는지 본다 — grace 초 안에 못 붙으면 옛 망으로 되돌린다.
    Tailscale 을 만지는 건 한 수신만 (자물쇠 파일), 중계 주소 맞추기는 모든 수신이."""
    import msvcrt
    lk_ = [None]

    def lock():
        if lk_[0]:
            return True
        f = None
        try:
            f = open(os.path.join(HERE, "moonview_migrate.lock"), "a+")
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            lk_[0] = f
            return True
        except Exception:
            if f:
                f.close()
            return False

    def rd(path):
        try:
            with open(path, encoding="utf-8") as fp:
                return json.load(fp)
        except Exception:
            return {}

    def res(**kw):
        d = rd(MIG_RES)
        d.update(kw, t=time.time(), ver=VERSION)
        try:
            with open(MIG_RES, "w", encoding="utf-8") as fp:
                json.dump(d, fp, ensure_ascii=False)
        except Exception as e:
            log("이사 결과 저장 실패", repr(e))

    def wait_new(srv, n=40):
        for _ in range(n):
            ip = tailscale_ip()
            if ip and ts_ctrl().rstrip("/") == srv:
                return ip
            time.sleep(1)
        return ""

    def wait_old(old_ip, n=40):
        for _ in range(n):
            if tailscale_ip() == old_ip:
                return True
            time.sleep(1)
        return False

    last_want = 0.0
    while True:
        time.sleep(10)
        m = rd(MIG_PATH)
        if not m or m.get("step") not in ("stage", "cut"):
            continue
        try:
            srv = str(m["srv"]).rstrip("/")
            host = srv.split("//")[-1]
            v = m.get("v")
            if m["step"] == "cut" and time.time() >= m.get("at", 0) and time.time() - last_want >= 30:
                last_want = time.time()
                want = m["hub"] if ts_ctrl().rstrip("/") == srv else m["old_hub"]
                if cfg.get("hub") != want:
                    cfg["hub"] = want
                    log("이사: 중계 주소", want)
            if not lock():
                continue
            r = rd(MIG_RES)
            prof = ts_profiles()
            new = [p for p in prof if p[1] == host]
            cur = [p for p in prof if p[2]]
            if m["step"] == "stage" and r.get("sv") != v:
                if new:
                    res(sv=v, stage="ok", new=new[0][0], note="이미 있음")
                    continue
                if not cur:
                    res(sv=v, stage="실패", why="지금 프로필 모름")
                    continue
                old_id, old_ip = cur[0][0], tailscale_ip()
                log("이사 준비: 새 망 프로필 만들기")
                rr = ts_run("login", "--login-server=" + srv, "--auth-key=" + m["key"], "--unattended",
                            "--accept-dns=false", "--timeout=60s", timeout=90)
                ip = wait_new(srv)
                ts_run("switch", old_id, timeout=60)
                back = wait_old(old_ip)
                nid = [p[0] for p in ts_profiles() if p[1] == host]
                if ip:
                    res(sv=v, stage="ok", ip=ip, old=old_id, new=(nid or [""])[0], back=back)
                else:
                    res(sv=v, stage="실패", back=back,
                        why=(rr.stderr or rr.stdout or b"").decode("utf-8", "replace").strip()[-200:])
                log("이사 준비 끝", ip or "실패", "옛 망 돌아옴" if back else "옛 망 안 돌아옴")
            elif m["step"] == "cut" and time.time() >= m.get("at", 0) and r.get("cv") != v:
                if not new:
                    res(cv=v, cut="실패", why="새 망 프로필 없음")
                    continue
                if new[0][2]:
                    res(cv=v, cut="ok", ip=tailscale_ip(), note="이미 새 망")
                    continue
                old_id, old_ip = cur[0][0] if cur else "", tailscale_ip()
                log("이사: 새 망으로 바꿈")
                ts_run("switch", new[0][0], timeout=60)
                ip = wait_new(srv, 60)
                cfg["hub"] = m["hub"]
                save_cfg_items({"hub": m["hub"], "hub_old": m["old_hub"]})
                ok, end = False, time.time() + int(m.get("grace", 300))
                while ip and time.time() < end:
                    try:
                        socket.create_connection((m["hub"], cfg.get("port", 47800)), timeout=5).close()
                        ok = True
                        break
                    except Exception:
                        time.sleep(5)
                if ok:
                    res(cv=v, cut="ok", ip=ip)
                    log("이사 끝 — 새 망", ip)
                else:
                    if old_id:
                        ts_run("switch", old_id, timeout=60)
                    cfg["hub"] = m["old_hub"]
                    save_cfg_items({"hub": m["old_hub"]})
                    back = wait_old(old_ip)
                    res(cv=v, cut="되돌림", ip=ip, back=back)
                    log("이사 실패 — 옛 망으로 되돌림", "돌아옴" if back else "안 돌아옴")
        except Exception as e:
            log("이사 오류", repr(e))


def acct_login_flow(cfg, kind, uid, pw, join=True, board=None, say=lambda t: None, email=""):
    """가입/로그인 → 이 PC 를 계정 망에 붙이고 → 로그인 저장 → (board=(번호 0=자동, 이름) 이면) 바둑판 자리 잡기,
    계정에 서버 PC 가 없으면 이 PC 가 서버 PC. → (성공?, 안내 글)"""
    srv = cfg.get("acct_srv") or ACCT_SRV
    say("확인 중…")
    c, r = acct_call(kind, dict({"id": uid, "pw": pw}, **({"email": email} if kind == "signup" and email else {})), srv=srv)
    if c != 200:
        return False, r.get("err") or "실패"
    tok = r["token"]
    if join:
        say("이 PC 를 내 계정에 연결하는 중… (1분쯤)")
        c, v = acct_call("viewkey", {}, tok=tok, srv=srv)
        if c != 200:
            return False, v.get("err") or "가입 키를 받지 못했습니다"
        ok, why = ts_join(v["key"], srv)
        if not ok:
            return False, why
    items = {"acct_srv": srv, "acct_id": r["id"], "acct_tok": base64.b64encode(dpapi(tok.encode("utf-8"), True)).decode("ascii")}
    if board != "keep":
        items["acct_board"] = bool(board)
        if board:
            items["agent_off"] = False                     # 바둑판에서 뺐던 PC 를 다시 넣음
            items["client_inst"] = True                    # Client 를 깐 PC — Manager 를 함께 깔아도 바둑판에 뜬다
    cfg.update(items)
    save_cfg_items(items)
    acct_refresh(cfg)
    if not board or board == "keep":
        return True, "완료"
    ip = tailscale_ip()
    if not ip:
        return False, "이 PC 의 연결 주소를 아직 못 받았습니다 — 잠시 뒤 다시 누르세요"
    say("바둑판 자리 잡는 중…")
    c, v = acct_call("slot", {"ip": ip, "no": int(board[0] or 0), "name": board[1]}, tok=tok, srv=srv)
    if c != 200:
        return False, v.get("err") or "번호를 정하지 못했습니다"
    items = {"no": int(v["no"]), "name": board[1]}
    c, h = acct_call("hub", tok=tok, srv=srv)
    if c == 200 and not h.get("hub"):                      # 계정의 첫 PC → 이 PC 가 서버 PC
        htok = secrets.token_urlsafe(24)
        c2, _ = acct_call("sethub", {"ip": ip, "port": 47800, "token": htok}, tok=tok, srv=srv)
        if c2 == 200:
            items.update(hub=ip, port=47800, token=htok)
            log("계정: 이 PC 가 서버 PC", ip)
    cfg.update(items)
    save_cfg_items(items)
    acct_refresh(cfg)
    return True, "완료"


def cap_dir(cfg):
    """캡처 저장 폴더 — 환경 설정에서 고른 곳, 없으면 사진 폴더\\Moon Viewer 캡처."""
    if cfg.get("cap_dir"):
        return cfg["cap_dir"]
    import ctypes
    p = ctypes.create_unicode_buffer(260)
    try:
        ctypes.windll.shell32.SHGetFolderPathW(0, 0x27, 0, 0, p)   # 사진 폴더 (OneDrive 로 옮겨 둔 것도)
    except Exception:
        pass
    return os.path.join(p.value or os.path.join(os.environ.get("USERPROFILE", HERE), "Pictures"), "Moon Viewer 캡처")


def capture_hwnd(h, no, name, folder=None):
    """창 하나의 안쪽을 그대로 찍어 사진 폴더 'Moon Viewer 캡처' 에 PNG 로 저장 (그래픽카드로 그리는 창도 — PrintWindow 2). → (경로, 까닭)"""
    import ctypes
    from ctypes import wintypes
    from PIL import Image
    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    r = wintypes.RECT()
    if not u.GetClientRect(h, ctypes.byref(r)) or r.right < 2 or r.bottom < 2:
        return None, "창 크기를 모름"
    w, ht = r.right, r.bottom
    hdc = u.GetDC(h)
    mdc = g.CreateCompatibleDC(hdc)
    bmp = g.CreateCompatibleBitmap(hdc, w, ht)
    old = g.SelectObject(mdc, bmp)
    try:
        if not u.PrintWindow(h, mdc, 3):                   # 1 = 안쪽만, 2 = 그래픽카드 그림까지
            g.BitBlt(mdc, 0, 0, w, ht, hdc, 0, 0, 0x00CC0020)
        bi = (ctypes.c_byte * 40)()
        ctypes.memmove(bi, struct.pack("<IiiHHIIiiII", 40, w, -ht, 1, 32, 0, 0, 0, 0, 0, 0), 40)
        buf = ctypes.create_string_buffer(w * ht * 4)
        g.GetDIBits(mdc, bmp, 0, ht, buf, bi, 0)
        im = Image.frombuffer("RGB", (w, ht), buf, "raw", "BGRX", 0, 1)
        if not im.getbbox():                               # 새까맣게 나오면 (그래픽카드 그림을 못 받은 창) 화면에서 그 자리를 찍는다
            pt = wintypes.POINT(0, 0)
            u.ClientToScreen(h, ctypes.byref(pt))
            sdc = u.GetDC(0)
            g.BitBlt(mdc, 0, 0, w, ht, sdc, pt.x, pt.y, 0x00CC0020)
            u.ReleaseDC(0, sdc)
            g.GetDIBits(mdc, bmp, 0, ht, buf, bi, 0)
            im = Image.frombuffer("RGB", (w, ht), buf, "raw", "BGRX", 0, 1)
    finally:
        g.SelectObject(mdc, old)
        g.DeleteObject(bmp)
        g.DeleteDC(mdc)
        u.ReleaseDC(h, hdc)
    try:
        d = folder or cap_dir({})
        os.makedirs(d, exist_ok=True)
        import re
        nm = re.sub(r'[\\/:*?"<>|\s]+', "_", str(name)).strip("_")[:40]
        path = os.path.join(d, "%s%s_%s.png" % (("%d번_" % no) if no else "", nm, time.strftime("%Y%m%d_%H%M%S")))
        im.save(path)
        return path, ""
    except Exception as e:
        return None, repr(e)[:80]


def caps_on():
    """Caps Lock 이 켜져 있는지."""
    try:
        import ctypes
        return bool(ctypes.windll.user32.GetKeyState(0x14) & 1)
    except Exception:
        return False


def run_login(cfg, mode="manager"):
    """문뷰 로그인 창 (RIMO 를 본뜬 가로형, 문뷰 남색).
    mode="manager"    : Manager 설치 때 — 아이디·비밀번호 + 자동 로그인 + (이 PC 도 바둑판에 띄우면) 이름·번호.
    mode="client"     : Client 설치 때 — 아이디·비밀번호 + 이름·번호 (한 번 로그인하면 늘 자동으로 붙는다).
    mode="client_edit": 바탕화면 'Moon Viewer Client' — 같은 로그인 창 (다시 로그인하며 번호·이름을 바꾼다).
    mode="main"       : 자동 로그인을 끈 Manager 가 바둑판을 열 때 — 아이디·비밀번호 + 자동 로그인.
    로그인하면 True."""
    import ctypes, queue, tkinter as tk
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    BG, CARD, LINE, FG, SUB, DIM = "#0e1736", "#1a2550", "#2b3a78", "#ffffff", "#c9d3f5", "#7f8bb8"
    ACC, ACC2, ERR, OK = "#5b7cfa", "#7591ff", "#ff9a9a", "#7ee7aa"
    setup = mode in ("manager", "client")                   # 설치 중 (계정 망에 붙인다)
    is_cli = mode in ("client", "client_edit")
    role_en = "Client" if is_cli else "Manager"
    root = tk.Tk()
    root.withdraw()
    root.title("Moon Viewer " + role_en)
    root.configure(bg=BG)
    root.resizable(False, False)
    try:
        root.iconbitmap(os.path.join(HERE, "moonview.ico"))
    except Exception:
        pass
    sc = root.winfo_fpixels("1i") / 96.0

    def px(v):
        return int(v * sc)

    icon = None
    try:
        from PIL import Image, ImageTk
        im = Image.open(os.path.join(HERE, "moonview.ico"))
        im.size = (256, 256)
        icon = ImageTk.PhotoImage(im.convert("RGBA").resize((px(40), px(40)), Image.LANCZOS))
    except Exception:
        pass
    LF, EF = ("맑은 고딕", 10), ("맑은 고딕", 11)

    # ── 머리: 아이콘 + 이름 + 어떤 로그인인지 ──
    head = tk.Frame(root, bg=BG)
    head.pack(fill="x", padx=px(26), pady=(px(20), px(14)))
    if icon:
        tk.Label(head, image=icon, bg=BG).pack(side="left")
    tk.Label(head, text="Moon Viewer", font=("Segoe UI Semibold", 17), fg=FG, bg=BG).pack(side="left", padx=(px(10), 0))
    tk.Label(head, text=role_en, font=("Segoe UI", 13), fg=ACC2, bg=BG).pack(side="left", padx=(px(7), 0), pady=(px(4), 0))
    kind_l = tk.Label(head, text="", font=("맑은 고딕", 10), fg=DIM, bg=BG)
    kind_l.pack(side="right")

    body = tk.Frame(root, bg=BG)
    body.pack(fill="x", padx=px(26))
    left = tk.Frame(body, bg=BG)
    left.pack(side="left", fill="y")
    right = tk.Frame(body, bg=BG)
    right.pack(side="left", fill="y", padx=(px(14), 0))

    rows = {}

    def field(key, label, show="", width=20):
        lb = tk.Label(left, text=label, font=LF, fg=SUB, bg=BG, anchor="e")
        box = tk.Frame(left, bg=CARD, highlightthickness=1, highlightbackground=LINE, highlightcolor=ACC)
        e = tk.Entry(box, font=EF, show=show, bg=CARD, fg=FG, insertbackground=FG, relief="flat", bd=0,
                     width=width, disabledbackground=CARD, disabledforeground=DIM)
        e.pack(fill="x", padx=px(9), pady=px(6))
        e.bind("<FocusIn>", lambda ev: box.config(highlightbackground=ACC))
        e.bind("<FocusOut>", lambda ev: box.config(highlightbackground=LINE))
        rows[key] = (lb, box)
        return e

    e_id = field("id", "아이디")
    e_pw = field("pw", "비밀번호", "●")
    e_pw2 = field("pw2", "비밀번호 확인", "●")
    e_em = field("em", "메일")                              # 가입 때만 — 로그인엔 안 쓰고 문제가 생겼을 때 연락용 (12-15 사용자)
    e_nm = field("nm", "이름")
    e_no = field("no", "번호", width=6)
    hint_no = tk.Label(left, text="비우면 빈 번호로", font=("맑은 고딕", 9), fg=DIM, bg=BG, anchor="w")

    def check(parent, text, on):
        v = {"on": on}
        lb = tk.Label(parent, font=("맑은 고딕", 10), fg=SUB, bg=BG, cursor="hand2", anchor="w")

        def paint():
            lb.config(text=("☑ " if v["on"] else "☐ ") + text, fg=FG if v["on"] else SUB)

        def flip(ev=None):
            if not st["busy"] and not st["done"]:
                v["on"] = not v["on"]
                paint()
                lay()
        lb.bind("<Button-1>", flip)
        paint()
        return lb, v

    st = {"mode": "login", "busy": False, "done": None, "x": 0.0, "ok": False}
    c_auto, v_auto = check(right, "자동 로그인", cfg.get("acct_auto", True) is not False)
    if not is_cli:                                         # Client 는 늘 자동 — 물을 것이 없다
        c_auto.pack(fill="x", pady=(0, px(8)))
    btn = tk.Label(right, text="", font=("맑은 고딕", 13, "bold"), fg="#ffffff", bg=ACC, width=8, cursor="hand2")
    btn.pack(fill="both", expand=True)
    c_board, v_board = check(root, "이 PC 도 바둑판에 띄우기 (이 PC 에서도 게임을 돌린다면)",
                             cfg.get("acct_board", mode != "manager") is not False)   # Manager 는 처음엔 끔 — 조종만 하는 PC 가 바둑판에 끼어 데이터만 먹었다 (12-15)

    bar = tk.Canvas(root, width=1, height=px(3), bg=BG, highlightthickness=0)
    msg = tk.Label(root, text="", font=("맑은 고딕", 10), fg=ERR, bg=BG, wraplength=px(440), justify="left", anchor="w")
    foot = tk.Frame(root, bg=BG)
    try:
        ver = "ver 1.%d" % (int(VERSION.rsplit(".", 1)[1]) - 100)
    except Exception:
        ver = ""
    tk.Label(foot, text=ver, font=("맑은 고딕", 9), fg=DIM, bg=BG).pack(side="left")
    sw = tk.Label(foot, text="", font=("맑은 고딕", 9, "underline"), fg=SUB, bg=BG, cursor="hand2")
    sw.pack(side="right")

    def lay():
        """지금 고른 것(로그인/회원가입, 보기만)에 맞춰 칸을 다시 늘어놓는다."""
        keys = ["id", "pw"] + (["pw2", "em"] if st["mode"] == "signup" else [])
        if is_cli:
            keys += ["nm", "no"]
        for k, (lb, box) in rows.items():
            lb.grid_forget()
            box.grid_forget()
        hint_no.grid_forget()
        for i, k in enumerate(keys):
            lb, box = rows[k]
            lb.grid(row=i, column=0, sticky="e", padx=(0, px(10)), pady=px(4))
            box.grid(row=i, column=1, sticky="w" if k == "no" else "we", pady=px(4))
            if k == "no":
                hint_no.grid(row=i, column=1, sticky="e", padx=(px(80), 0))
        kind_l.config(text=("회원가입" if st["mode"] == "signup" else "로그인"))
        btn.config(text="가입하기" if st["mode"] == "signup" else "로그인")
        sw.config(text="" if is_cli else ("이미 아이디가 있어요 — 로그인" if st["mode"] == "signup" else "처음이세요? 회원가입"))   # Client 는 가입 없이 로그인만 — 가입은 Manager 에서 (12-15 사용자·베타 '부컴에 깔 때 회원가입 창이 귀찮다')
        for w in (c_board, bar, msg, foot):
            w.pack_forget()
        if mode == "manager":                              # 바둑판에 뜨는 건 Client 를 깐 PC 만 (12-15)
            c_board.pack(fill="x", padx=px(26), pady=(px(10), 0))
            c_board.config(text="이 PC 는 바둑판을 보고 조종만 합니다. 이 PC 도 바둑판에 띄우려면 Client 도 설치하세요.",
                           fg=DIM, cursor="", wraplength=px(440), justify="left")
            c_board.unbind("<Button-1>")
        if st["busy"]:
            bar.pack(fill="x", padx=px(26), pady=(px(12), 0))
        msg.pack(fill="x", padx=px(26), pady=(px(10), 0))
        foot.pack(fill="x", padx=px(26), pady=(px(8), px(16)))

    def set_mode(m):
        if st["busy"] or st["done"]:
            return
        if is_cli:
            m = "login"
        st["mode"] = m
        msg.config(text="아이디는 영어 소문자·숫자 4~20자로 새로 만드세요. 메일은 문제가 생겼을 때 연락용이고 로그인엔 쓰지 않습니다."
                   if m == "signup" else ("Manager 에서 쓰는 아이디·비밀번호 그대로 넣으세요" if is_cli and not e_id.get() else ""), fg=SUB)
        lay()
        (e_id if not e_id.get() else e_pw).focus_set()

    def busy(on):
        st["busy"] = on
        for e in (e_id, e_pw, e_pw2, e_em, e_no, e_nm):
            e.config(state="disabled" if on else "normal")
        btn.config(bg="#3b4f9e" if on else ACC, cursor="watch" if on else "hand2")
        lay()

    def anim():                                            # 기다리는 동안 얇은 막대 위로 빛이 오간다
        if st["busy"]:
            w = max(bar.winfo_width(), 1)
            st["x"] = (st["x"] + w / 90.0) % (w * 1.4)
            x = st["x"] - w * 0.3
            bar.delete("all")
            bar.create_rectangle(0, 0, w, px(3), fill=CARD, width=0)
            bar.create_rectangle(max(0, x), 0, min(w, x + w * 0.3), px(3), fill=ACC2, width=0)
        root.after(16, anim)

    q = queue.Queue()

    def go():
        kind = st["mode"]
        uid, pw, pw2 = e_id.get().strip().lower(), e_pw.get(), e_pw2.get()
        if not uid or not pw:
            msg.config(text="아이디와 비밀번호를 넣으세요", fg=ERR)
            return
        if "@" in uid:                                     # 베타 사용자가 이메일을 아이디 칸에 넣어 계속 틀림 (12-14)
            msg.config(text="아이디 칸에는 이메일이 아니라 가입할 때 정한 아이디(예: %s)를 넣으세요" % uid.split("@")[0], fg=ERR)
            return
        if kind == "signup" and any(ord(ch) > 126 or ch.isspace() for ch in pw):
            msg.config(text="비밀번호에 한글·띄어쓰기는 쓸 수 없습니다 — 한/영 키를 눌러 영어로 바꾸세요", fg=ERR)
            return
        if kind == "signup" and pw != pw2:
            msg.config(text="비밀번호 확인이 다릅니다", fg=ERR)
            return
        import re
        email = e_em.get().strip() if kind == "signup" else ""
        if kind == "signup" and not re.match(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$", email):
            msg.config(text="메일 주소를 넣으세요 — 문제가 생겼을 때 연락용이고, 로그인은 아이디로 합니다", fg=ERR)
            return
        board = "keep"                                     # Manager 는 바둑판에 뜨는지를 건드리지 않는다 (Client 를 함께 깐 PC 는 그대로)
        if is_cli:
            no, nm = e_no.get().strip(), e_nm.get().strip()
            if no and not (no.isdigit() and 1 <= int(no) <= 99):
                msg.config(text="번호는 1~99 (비우면 빈 번호로)", fg=ERR)
                return
            if not nm:
                msg.config(text="이 PC 의 이름을 넣으세요", fg=ERR)
                return
            board = (int(no or 0), nm[:30])
        if setup:
            from tkinter import messagebox
            cu = ts_ctrl().rstrip("/")
            if cu and cu != (cfg.get("acct_srv") or ACCT_SRV).rstrip("/") and tailscale_ip():
                if not messagebox.askyesno("Moon Viewer", "이 PC 는 지금 다른 Tailscale 망(%s)에 붙어 있습니다.\n"
                                           "문뷰 계정 망으로 바꾸면 예전 망의 PC 들과는 끊깁니다. 계속할까요?" % cu, parent=root):
                    return
        auto = v_auto["on"] or is_cli
        last = {"id": uid, "name": e_nm.get().strip()[:30], "no": e_no.get().strip()}
        cfg["acct_last"] = last
        save_cfg_items({"acct_last": last})
        busy(True)

        def th():
            try:
                ok, why = acct_login_flow(cfg, kind, uid, pw, join=setup, board=board, say=lambda t: q.put(("say", t)), email=email)
                if ok:
                    it = {"acct_auto": auto}
                    if setup:                              # 이 PC 가 무엇인지 (Manager 를 Client 로 낮추지는 않는다)
                        it["acct_role"] = "manager" if (mode == "manager" or cfg.get("acct_role") == "manager") else "client"
                    cfg.update(it)
                    save_cfg_items(it)
                q.put(("end", ok, why))
            except Exception as e:
                log("로그인 오류", repr(e))
                q.put(("end", False, "오류: %r" % e))
        threading.Thread(target=th, daemon=True).start()

    def poll():
        try:
            while True:
                m = q.get_nowait()
                if m[0] == "say":
                    msg.config(text=m[1], fg=SUB)
                elif m[1]:
                    st["ok"] = True
                    st["done"] = True
                    busy(False)
                    if mode == "main":
                        root.destroy()
                        return
                    if mode == "client_edit":
                        msg.config(text="✓  로그인되었습니다 — %d번 '%s' 으로 연결합니다" % (int(cfg.get("no") or 0), cfg.get("name", "")), fg=OK)
                    else:
                        msg.config(text="✓  %s되었습니다 — 설치를 마무리합니다…" % ("가입" if st["mode"] == "signup" else "로그인"), fg=OK)
                    root.after(1600, root.destroy)
                else:
                    busy(False)
                    why = m[2]
                    if "틀립니다" in why:                   # 비밀번호가 틀렸을 때 흔한 까닭을 바로 알려 준다
                        pw_ = e_pw.get()
                        if any(ord(ch) > 126 for ch in pw_):
                            why += "\n비밀번호가 한글로 입력됐습니다 — 한/영 키를 눌러 영어로 바꾸세요"
                        elif caps_on():
                            why += "\nCaps Lock 이 켜져 있습니다 — 끄고 다시 넣으세요"
                        else:
                            why += "\n아이디는 이메일이 아닌 가입 때 정한 아이디입니다 (5번 틀리면 15분 잠김)"
                    msg.config(text=why, fg=ERR)
        except queue.Empty:
            pass
        root.after(100, poll)

    def click(ev=None):
        if not st["busy"] and not st["done"]:
            go()

    btn.bind("<Button-1>", click)
    btn.bind("<Enter>", lambda ev: (not st["busy"]) and btn.config(bg=ACC2))
    btn.bind("<Leave>", lambda ev: (not st["busy"]) and btn.config(bg=ACC))
    sw.bind("<Button-1>", lambda ev: set_mode("login" if st["mode"] == "signup" else "signup"))
    root.bind("<Return>", click)
    last = cfg.get("acct_last") or {}                      # 마지막에 친 아이디·이름·번호 (비밀번호는 저장하지 않는다)
    e_id.insert(0, last.get("id") or cfg.get("acct_id") or "")
    lno = last.get("no", cfg.get("no") if cfg.get("acct_id") else "")
    if str(lno or "").isdigit() and int(lno):
        e_no.insert(0, str(int(lno)))
    e_nm.insert(0, last.get("name") or (cfg.get("name") if cfg.get("acct_id") else "") or os.environ.get("COMPUTERNAME", "") or socket.gethostname())
    set_mode("login" if (e_id.get() or not setup) else "signup")
    root.update_idletasks()
    try:                                                   # 제목 막대도 어둡게 (윈도우 10 20H1·11)
        h = ctypes.windll.user32.GetParent(root.winfo_id())
        v = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(h), 20, ctypes.byref(v), 4)
    except Exception:
        pass
    w, h2 = root.winfo_reqwidth(), root.winfo_reqheight()
    root.geometry("+%d+%d" % ((root.winfo_screenwidth() - w) // 2, max(0, (root.winfo_screenheight() - h2) // 2 - px(40))))
    root.deiconify()
    root.attributes("-topmost", True)
    root.after(100, poll)
    root.after(16, anim)
    root.mainloop()
    return st["ok"]


# ───────────────────────── 보는 쪽 ─────────────────────────
def pc_spec():
    """이 PC 사양 한 줄 — CPU·코어·램·그래픽카드·화면 (회사 바둑판이 왜 버벅이는지 집에서 보려고)."""
    import ctypes, winreg
    out = []
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            out.append("CPU " + winreg.QueryValueEx(k, "ProcessorNameString")[0].strip())
    except Exception:
        pass
    out.append("코어 %d" % (os.cpu_count() or 0))
    try:
        class MS(ctypes.Structure):
            _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong), ("tot", ctypes.c_ulonglong), ("avail", ctypes.c_ulonglong),
                        ("a", ctypes.c_ulonglong), ("b", ctypes.c_ulonglong), ("c", ctypes.c_ulonglong), ("d", ctypes.c_ulonglong),
                        ("e", ctypes.c_ulonglong)]
        m = MS(); m.l = ctypes.sizeof(MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        out.append("램 %.0fGB(남음 %.1f)" % (m.tot / 2**30, m.avail / 2**30))
    except Exception:
        pass
    gpus = []
    try:
        base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as k:
            for i in range(20):
                try:
                    sub = winreg.EnumKey(k, i)
                except OSError:
                    break
                try:
                    with winreg.OpenKey(k, sub) as s:
                        gpus.append(winreg.QueryValueEx(s, "DriverDesc")[0])
                except Exception:
                    pass
    except Exception:
        pass
    if gpus:
        out.append("그래픽 " + " / ".join(dict.fromkeys(gpus)))
    try:
        u = ctypes.windll.user32
        out.append("화면 %dx%d 모니터 %d개" % (u.GetSystemMetrics(78), u.GetSystemMetrics(79), u.GetSystemMetrics(80)))
    except Exception:
        pass
    return " · ".join(out)


def view_log_fwd(cfg, st, slock):
    """바둑판이 중계와 다른 PC 에 있으면(회사 등) 자기 기록을 5초마다 중계로 보낸다 — 집 중계의 moonview_view_<주소>.log.
    30초마다 CPU 사용률(전체·바둑판)도 한 줄. 중계와 같은 PC(집)면 아무것도 안 한다."""
    import collections, ctypes
    try:
        if cfg["hub"] in ("127.0.0.1", "localhost", "") or cfg["hub"] == tailscale_ip():
            return
    except Exception:
        pass
    q = collections.deque(maxlen=400)
    LOG_FWD.append(q.append)
    k = ctypes.windll.kernel32
    FT = ctypes.c_ulonglong
    def sys_t():
        i, kk, uu = FT(), FT(), FT()
        k.GetSystemTimes(ctypes.byref(i), ctypes.byref(kk), ctypes.byref(uu))
        return i.value, kk.value + uu.value
    def me_t():
        a, b_, kk, uu = FT(), FT(), FT(), FT()
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.GetProcessTimes(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.byref(a), ctypes.byref(b_), ctypes.byref(kk), ctypes.byref(uu))
        return kk.value + uu.value
    sent_spec, last, prev = None, 0.0, None
    while True:
        time.sleep(5)
        s = st["sock"]
        if not s:
            continue
        now = time.time()
        if sent_spec is not s:                             # 붙을 때마다 사양 한 줄
            sent_spec = s
            log("바둑판 PC 사양", pc_spec())
        if now - last >= 30:
            last = now
            cur = (sys_t(), me_t(), time.perf_counter())
            if prev:
                (i0, t0), m0, w0 = prev
                (i1, t1), m1, w1 = cur
                tot = max(1, t1 - t0)
                th, pa, gap = st.pop("n_th", 0), st.pop("n_paste", 0), st.pop("tk_gap", 0.0)
                log("CPU 30초: 전체 %.0f%% · 바둑판 %.0f%% (코어 %d개 기준) · 작은 그림 받음 %.1f장/초 · 붙임 %.1f장/초 · 바둑판 가장 긴 멈춤 %.2f초" % (
                    100 * (1 - (i1 - i0) / tot), 100 * (m1 - m0) / tot, os.cpu_count() or 0, th / (w1 - w0), pa / (w1 - w0), gap))
            prev = cur
        if not q:
            continue
        lines = []
        while q and sum(len(x) for x in lines) < 12000:
            lines.append(q.popleft())
        try:
            with slock:
                send_msg(s, T_DIAG, ("기록\n" + "\n".join(lines)).encode("utf-8"))
        except Exception:
            pass


def run_view(cfg):
    import tkinter as tk
    from PIL import Image, ImageTk
    st = {"agents": [], "thumbs": {}, "dirty": set(), "conn": False, "relayout": True,
          "sock": None, "focus": (None, 0), "big": None, "stats": {}, "mon": {"ms": 0, "q": 0}, "fwait": {}}
    lock, slock = threading.Lock(), threading.Lock()
    threading.Thread(target=check_lnk, daemon=True).start()   # 바탕화면 '문뷰 점검' 아이콘 (한 번만)

    def send_focus(aid, w=0):
        """중계에 "이 PC 크게 보내줘" (aid=None 이면 그만)."""
        st["focus"] = (aid, w)
        s = st["sock"]
        if s:
            try:
                with slock:
                    send_msg(s, T_FOCUS, json.dumps({"id": aid or "", "w": w,
                                                     "crop": bool(aid and big.get("crop"))}).encode("utf-8"))
            except Exception:
                pass

    def net():
        while True:
            s = None
            try:
                s = socket.create_connection((cfg["hub"], cfg["port"]), timeout=10)
                s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)   # 마우스·키를 바로
                s.settimeout(60)
                send_msg(s, T_HELLO, hello(cfg, "viewer"))
                st["conn"], st["sock"] = True, s
                if st["focus"][0]:                         # 크게 보던 중에 다시 붙음
                    send_focus(*st["focus"])
                while True:
                    typ, body = recv_msg(s)
                    if typ == T_LIST:
                        with lock:
                            st["agents"] = json.loads(body.decode("utf-8"))
                            st["relayout"] = True
                        acct_sync_slots(cfg, st["agents"])
                        me_ = cfg["id"] or socket.gethostname()
                        if not acct_exposed(cfg) and not st.get("self_drop") and any(a["id"] == me_ for a in st["agents"]):
                            st["self_drop"] = True             # Manager 만 깐 이 PC 가 바둑판에 남아 있음 — 뺀다 (12-15 '회사 PC 가 바둑판에 뜬다')
                            with slock:
                                send_msg(s, T_RENAME, json.dumps({"drop": [me_]}).encode("utf-8"))
                            log("이 PC 는 Manager 만 깔려 있어 바둑판에서 뺌", me_)
                            ip_ = tailscale_ip()
                            if ip_ and cfg.get("acct_tok"):     # 서버 자리표의 번호도 비운다 (새 Client 가 쓸 수 있게)
                                threading.Thread(target=lambda: acct_call("slots_sync", {"slots": [{"ip": ip_, "no": 0, "name": ""}]},
                                                                          tok=acct_tok(cfg), srv=cfg.get("acct_srv"), timeout=10), daemon=True).start()
                    elif typ == T_UPDATE:
                        st["upd"] = json.loads(body.decode("utf-8"))
                    elif typ == T_STAT:
                        st["stats"] = json.loads(body.decode("utf-8"))
                    elif typ == T_MON:
                        st["mon"] = json.loads(body.decode("utf-8"))
                    elif typ == T_VUPDATE:
                        st["vupd"] = body
                    elif typ == T_SPOT:                    # 같은 아이디 바둑판끼리 자리 단추 (아래 tick 에서 반영)
                        st["spot_in"] = json.loads(body.decode("utf-8"))
                    elif typ == T_FILE:
                        hdr, data = file_unpack(body)
                        q = st["fwait"].get(hdr.get("rid"))
                        if q:
                            q.put((hdr, data))
                    elif typ == T_CLIP:                    # 크게 보던 PC 에서 복사한 글 → 내 클립보드 (옆 PC 로 넘기면 거기에도 넣어 줌)
                        txt = body.decode("utf-8", "replace")
                        if not clip_set(txt):
                            log("복사한 글 받았는데 클립보드에 못 넣음", len(txt))
                    elif typ == T_CUR:
                        (n,) = struct.unpack(">H", body[:2])
                        with lock:
                            st["cur"] = (body[2:2 + n].decode("utf-8"), body[2 + n:])
                    elif typ in (T_THUMB, T_BIG):
                        (n,) = struct.unpack(">H", body[:2])
                        aid = body[2:2 + n].decode("utf-8")
                        with lock:
                            if typ == T_THUMB:
                                st["thumbs"][aid] = body[2 + n:]
                                st["dirty"].add(aid)
                                st["n_th"] = st.get("n_th", 0) + 1   # 30초 통계 (view_log_fwd)
                            else:
                                st["big"] = (aid, body[2 + n:])
            except Exception as e:
                log("중계와 끊김 — 3초 뒤 다시", repr(e))
            finally:
                st["conn"], st["sock"] = False, None
                try:
                    if s:
                        s.close()
                except Exception:
                    pass
            time.sleep(3)

    BG, SEL = "#0c1426", "#ff2020"
    # 문뷰 색 (12-21 사용자: 홈페이지 moonviewer.kr 와 같은 톤 — 남색 바탕 · 산호색 강조 · 달빛 금색 · 둥근 단추. 새 기능도 늘 이 색으로)
    MVC = {"bar": "#111c34", "btn": "#1d2b4d", "line": "#25345a", "acc": "#e8572f", "moon": "#d9b45a", "ink": "#eef1f8", "soft": "#aab4cc"}
    try:                                                   # 작업 표시줄에 파이썬 대신 MoonView 마크가 뜨게
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MoonView.Board")
    except Exception:
        pass
    root = tk.Tk()

    def tk_err(*ei):                                       # 단추·타이머 안의 오류도 기록 (화면엔 안 보이니)
        import traceback
        log("바둑판 오류", "".join(traceback.format_exception(*ei))[-1500:])
    root.report_callback_exception = tk_err
    root.title(APP_NAME)
    try:                                                   # 프로그램 마크 (바둑판·큰 창 모두)
        root._icons = [tk.PhotoImage(master=root, data=d) for d in ICON_PNG]
        if os.path.exists(os.path.join(HERE, "moonview.ico")):   # 설치 때 넣은 역할 아이콘 (Manager 무지개 / Client 주황) — 예전엔 계정 설치 PC 만 써서 집 메인 PC 가 파란 옛 마크였다 (12-15)
            im = Image.open(os.path.join(HERE, "moonview.ico"))
            im.size = (256, 256)
            im = im.convert("RGBA")
            root._icons = [ImageTk.PhotoImage(im.resize((n, n), Image.LANCZOS), master=root) for n in (256, 48, 32, 16)]
        root.iconphoto(True, *root._icons)
    except Exception:
        pass

    def pin_info():                                        # 작업 표시줄에 고정해도 파이썬 마크가 아니라 MoonView 마크·명령으로 고정되게
        try:
            import ctypes, uuid
            from ctypes import wintypes as wt
            class PK(ctypes.Structure):
                _fields_ = [("g", ctypes.c_ubyte * 16), ("pid", wt.DWORD)]
            class PV(ctypes.Structure):
                _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort),
                            ("r3", ctypes.c_ushort), ("p", ctypes.c_wchar_p), ("pad", ctypes.c_void_p)]
            def key(n):
                k = PK(); ctypes.memmove(k.g, uuid.UUID("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3").bytes_le, 16); k.pid = n
                return k
            iid = (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID("886d8eeb-8cf2-4446-8d02-cdba1dbdcf99").bytes_le)
            ps = ctypes.c_void_p()
            sh = ctypes.WinDLL("shell32")
            hw = int(root.wm_frame(), 16)
            hr = sh.SHGetPropertyStoreForWindow(wt.HWND(hw), ctypes.byref(iid), ctypes.byref(ps))
            if hr != 0:
                log("고정 아이콘 정보 실패", hw, hr)
                return
            vt = ctypes.cast(ps, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            setv = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(PK), ctypes.POINTER(PV))(vt[6])
            here = os.path.dirname(os.path.abspath(__file__))
            pyw = sys.executable.replace("python.exe", "pythonw.exe")
            ico = ico_path(here)
            try:                                                                  # 시작 메뉴 바로가기 (고정하면 이걸로)
                start_link(os.path.join(os.environ["APPDATA"], r"Microsoft\Windows\Start Menu\Programs", APP_NAME + ".lnk"),
                           pyw, os.path.join(here, "moonview.py"), ico)
            except Exception as e:
                log("시작 메뉴 바로가기 실패", repr(e))
            vals = [(5, "MoonView.Board"),                                       # 프로그램 이름표
                    (2, '"%s" "%s" view' % (pyw, os.path.join(here, "moonview.py"))),   # 고정 아이콘을 누르면 실행할 명령
                    (4, APP_NAME)]                                               # 고정 아이콘 이름
            if os.path.exists(ico):
                vals.append((3, ico + ",0"))                                     # 고정 아이콘 그림
            for n, s in vals:
                v = PV(); v.vt = 31; v.p = s                                     # 31 = 글자(VT_LPWSTR)
                setv(ps, ctypes.byref(key(n)), ctypes.byref(v))
            ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(vt[7])(ps)       # Commit
            ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt[2])(ps)      # Release
            log("고정 아이콘 정보 넣음", hw)
        except Exception as e:
            log("고정 아이콘 정보 실패", repr(e))
    root.after(300, pin_info)
    main_geo = {"norm": None, "job": None}
    try:                                                   # 지난번에 맞춰 둔 자리·크기 (켜진 모니터 밖이면 무시)
        import re as _re, ctypes as _ct
        from ctypes import wintypes as _wt
        _g = cfg.get("main_geo")
        _m = _re.match(r"(\d+)x(\d+)([+-]-?\d+)([+-]-?\d+)", str((_g or [""])[0]))
        if _m:
            _w, _h, _x, _y = (int(v.replace("+", "")) for v in _m.groups())
            if not _ct.windll.user32.MonitorFromPoint(_wt.POINT(_x + _w // 2, _y + 15), 0):
                _m = None
    except Exception:
        _m = None
    if _m:
        root.geometry(_g[0])
        main_geo["norm"] = _g[0]
        if _g[1]:
            root.state("zoomed")
    else:
        root.geometry("1500x900")
        root.state("zoomed")                               # 화면 꽉 차게 — 작은 모니터에서 아래 버튼 줄이 잘리지 않게

    def main_geo_save():
        main_geo["job"] = None
        try:
            z = root.state() == "zoomed"
            g = [main_geo["norm"] or root.geometry(), z]
            if g != cfg.get("main_geo"):
                cfg["main_geo"] = g
                save_cfg_items({"main_geo": g})
        except Exception:
            pass

    def main_geo_seen(e):
        if e.widget is not root:
            return
        try:
            if root.state() == "normal":
                main_geo["norm"] = root.geometry()         # 최대화 전 자리 (최대화로 닫아도 풀면 이 자리)
        except Exception:
            return
        if main_geo["job"]:
            root.after_cancel(main_geo["job"])
        main_geo["job"] = root.after(1500, main_geo_save)  # 옮기거나 키우고 1.5초 뒤 저장 (갑자기 꺼져도 남게)

    root.bind("<Configure>", main_geo_seen, add="+")
    root.configure(bg=BG)
    bar = tk.Frame(root, bg=MVC["bar"])
    bar.pack(side="bottom", fill="x")
    status = tk.Label(bar, anchor="w", bg=MVC["bar"], fg="#d0d0d0", font=("맑은 고딕", 10), padx=8)
    tabbar = tk.Frame(root, bg=MVC["bar"])

    # ── 문뷰 둥근 단추 (12-21 사용자: 설정 창처럼 모서리를 깎아 위 줄·아래 줄·고르기 창까지 같은 모양으로) ──
    _pill = {"img": {}, "fnt": {}}
    try:
        import tkinter.font as _tkf
        from PIL import Image as _PI, ImageDraw as _PD, ImageTk as _PT
    except Exception:
        _PI = None

    def pill_light(c, k=0.16):
        r, g, b = (int(c[n:n + 2], 16) for n in (1, 3, 5))
        return "#%02x%02x%02x" % tuple(int(v + (255 - v) * k) for v in (r, g, b))

    def pill_img(wd, ht, col, edge=None):
        """둥근 바탕 그림 (4배로 그려 줄여 가장자리 매끈 · 설정 창과 같은 반지름)."""
        k = (wd, ht, col, edge)
        if k not in _pill["img"]:
            S = 4
            im = _PI.new("RGBA", (wd * S, ht * S), (0, 0, 0, 0))
            _PD.Draw(im).rounded_rectangle((0, 0, wd * S - 1, ht * S - 1), radius=min(ht // 2, 9) * S, fill=col,
                                           outline=edge, width=2 * S if edge else 0)
            _pill["img"][k] = _PT.PhotoImage(im.resize((wd, ht), _PI.LANCZOS), master=root)
        return _pill["img"][k]

    def pill_paint(w, col=None, edge=..., padx=None, pady=None, hover=False):
        """Label w 를 둥근 단추로 칠함 — 글이나 색을 바꾼 뒤 다시 부른다. 그림을 못 쓰면 네모 단추."""
        if col is not None:
            w._pc = col
        if edge is not ...:
            w._pe = edge
        if padx is not None:
            w._px = padx
        if pady is not None:
            w._py = pady
        c = getattr(w, "_pc", MVC["btn"])
        c = pill_light(c) if hover else c
        if _PI is None:
            w.configure(bg=c, padx=getattr(w, "_px", 12), pady=getattr(w, "_py", 4))
            return
        fk = str(w.cget("font"))
        if fk not in _pill["fnt"]:
            _pill["fnt"][fk] = _tkf.Font(root=root, font=w.cget("font"))
        f = _pill["fnt"][fk]
        wd = f.measure(w.cget("text")) + 2 * getattr(w, "_px", 12)
        ht = f.metrics("linespace") + 2 * getattr(w, "_py", 4)
        w.configure(image=pill_img(wd, ht, c, getattr(w, "_pe", None)), compound="center", padx=0, pady=0, bd=0,
                    bg=w.master.cget("bg"), highlightthickness=0)

    def pill_btn(parent, text, cmd, col=None, fg=None, font=("맑은 고딕", 10), padx=12, pady=4):
        """둥근 단추 하나 (누르고 그 위에서 떼면 cmd) — 마우스를 올리면 조금 밝게."""
        w = tk.Label(parent, text=text, font=font, fg=fg or MVC["ink"], cursor="hand2", bg=parent.cget("bg"))
        w._cmd = cmd
        w.bind("<ButtonRelease-1>", lambda e: w._cmd() if 0 <= e.x < w.winfo_width() and 0 <= e.y < w.winfo_height() else None)
        w.bind("<Enter>", lambda e: pill_paint(w, hover=True))
        w.bind("<Leave>", lambda e: pill_paint(w))
        pill_paint(w, col or MVC["btn"], padx=padx, pady=pady)
        return w
    tabbar.pack(side="top", fill="x")
    grid = tk.Frame(root, bg=BG)
    grid.pack(fill="both", expand=True, padx=4, pady=4)
    lst_fr = tk.Frame(root, bg=BG)                         # [메인 리스트] — 보일 때만 grid 자리에
    view = {"tab": "grid", "lst_t": 0.0}
    cells, sel, size, hold = {}, [None], [0, 0, 0.0], [0.0]
    opened = {}                                            # 주소 → 띄워둔 Moonlight 번호 (다시 누르면 재접속 없이 앞으로)
    try:                                                   # 지난번 바둑판이 띄워 둔 고화질은 다 끈다 — 다시 고르면 그때 새로 켠다
        with open(OPENED_PATH, encoding="utf-8") as fp:
            for _a, _p in json.load(fp).items():
                if "moonlight" in MoonKeys.proc_name(_p):  # 번호가 다른 프로그램에 다시 쓰였으면 건드리지 않는다
                    try:
                        os.kill(int(_p), 9)
                        log("지난번 고화질 끔", _a)
                    except Exception:
                        pass
        with open(OPENED_PATH, "w", encoding="utf-8") as fp:
            json.dump({}, fp)
    except Exception:
        pass
    hk = hk_load(cfg)
    mk = MoonKeys(hk, bool(cfg.get("hotkeys_off")))
    mk.up_cb = lambda vk: hot_held.discard(vk)
    mk.start()
    if int(cfg.get("smooth_kbps") or 0) == 10000 and not cfg.get("kbps_1211"):
        # 10Mb 는 큰 사진·숨긴 연결이 같이 올라가던 때 낮춘 값 — 그 원인을 고친 지금은 너무 낮아 화면이 크게 바뀔 때(클라 확대 등) 흐렸다 선명해짐
        cfg.update(smooth_kbps=15000, kbps_1211=True)
        save_cfg_items({"smooth_kbps": 15000, "kbps_1211": True})
    if int(cfg.get("smooth_kbps") or 0) == 15000 and not cfg.get("kbps_1212"):
        # 절전 해제·클라 전환처럼 화면이 통째로 바뀔 때 15Mb 로는 그 몇 장을 크게 뭉개 '확 흐려졌다 돌아옴' (12-12) — 20Mb 로
        cfg.update(smooth_kbps=20000, kbps_1212=True)
        save_cfg_items({"smooth_kbps": 20000, "kbps_1212": True})
        log("고화질 화질 15000 → 20000")
    if not cfg.get("res_1212"):
        # 2560x1440·20Mb 는 한 장이 커서 게임 PC 쪽 인터넷에서 조각이 뭉텅이로 빠짐 → 멈춤·흐림·'느린 연결' 빨간 글씨 반복 (12-12 17시 실측:
        # 14장 통째 빠짐, 이 PC 쪽 버림 0). 1920x1080·12Mb = 화소당 화질은 같고(5.4→5.8) 한 장 크기는 0.6배.
        cfg.update(smooth_kbps=12000, smooth_w=1920, res_1212=True)
        save_cfg_items({"smooth_kbps": 12000, "smooth_w": 1920, "res_1212": True})
        log("고화질 2560x1440 20000 → 1920x1080 12000")
    if cfg.get("smooth_w") == 1920 and not cfg.get("res_native_1212"):
        # 1920 으로 줄인 건 끊김 대책이었지만 끊김은 보내는 양(Mb)이 좌우 — 해상도를 줄이면 2560 게임 화면의 작은 글씨만 뭉개짐
        cfg.update(smooth_w=None, res_native_1212=True)
        save_cfg_items({"smooth_w": None, "res_native_1212": True})
        log("고화질 해상도 1920 상한 풂 — 게임 PC 원래 해상도로")
    if not cfg.get("kbps_8_1212"):
        # 작업을 시작해 화면이 확 바뀌는 순간 큰 장이 몰려 게임 PC 쪽 회선이 0.5초어치(33장)를 통째로 버림 → 멈춤·흐림 반복
        # (12-12 18:13 no6 실측, 가만히 있을 땐 1초에 1장이라 멀쩡). 핑은 0.1초 간격 312/312 깨끗 = 길은 멀쩡, 몰릴 때만 넘침.
        # 흐림이 조금 늘더라도 멈추지 않는 쪽으로 12 → 8Mb.
        cfg.update(smooth_kbps=8000, kbps_8_1212=True, kbps_1211=True, kbps_1212=True)   # 옛 자동 올리기(10→15→20)가 고른 값을 덮지 않게
        save_cfg_items({"smooth_kbps": 8000, "kbps_8_1212": True, "kbps_1211": True, "kbps_1212": True})
        log("고화질 12000 → 8000")
    try:                                                   # Moonlight 가 경고(원격 마우스 모드)를 보여 주느라 연결 전에 3.5초를 그냥 기다린다
        import winreg                                      # (StreamSegue.qml: 경고 있으면 3000+500ms 뒤 session.start) — 경고 보기를 끈다
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Moonlight Game Streaming Project\Moonlight") as rk:
            try:
                cur = winreg.QueryValueEx(rk, "confwarnings")[0]
            except OSError:
                cur = None
            if str(cur).lower() != "false":
                winreg.SetValueEx(rk, "confwarnings", 0, winreg.REG_SZ, "false")
                log("Moonlight 시작 경고 끔 (연결 3.5초 빨라짐)")
    except Exception as ex:
        log("Moonlight 경고 끄기 실패", repr(ex))
        log("고화질 화질 10000 → 15000")

    DK = {"bg": MVC["bar"], "fg": MVC["ink"], "dim": MVC["soft"], "pill": MVC["btn"], "on": MVC["acc"], "hov": pill_light(MVC["btn"])}   # 설정 창도 문뷰 색

    def settings_dialog(tab=None):
        """[설정] — 한 쪽짜리 어두운 창: 줄마다 이름 + 단추 (12-17 사용자 그림: '이런 스타일로 단순하게, 보기 쉽게').
        단추를 누르면 바로 적용된다 (적용·취소 없음). 단축키 표는 [단축키 바꾸기…] 로 따로."""
        from tkinter import messagebox
        if view.get("dlg"):
            try:
                view["dlg"].destroy()
            except Exception:
                pass
        F, FB, FS = ("맑은 고딕", 10), ("맑은 고딕", 13, "bold"), ("맑은 고딕", 9)
        d = tk.Toplevel(root)
        view["dlg"] = d
        d.title("설정")
        d.configure(bg=DK["bg"])
        d.transient(root)
        d.resizable(False, False)
        box = tk.Frame(d, bg=DK["bg"], padx=20, pady=16)
        box.pack(fill="both", expand=True)
        tk.Label(box, text="설정", bg=DK["bg"], fg=DK["fg"], font=FB).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        rows = [0]
        groups = {}

        imgs = {}
        try:
            import tkinter.font as tkf
            from PIL import Image as PImage, ImageDraw as PDraw, ImageTk as PTk
            fnt = tkf.Font(root=d, family=F[0], size=F[1])
        except Exception:
            fnt = None

        def rimg(w, h, col):
            """둥근 단추 바탕 그림 (4배로 그려 줄여 가장자리를 매끈하게)."""
            k = (w, h, col)
            if k not in imgs:
                S = 4
                im = PImage.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
                PDraw.Draw(im).rounded_rectangle((0, 0, w * S - 1, h * S - 1), radius=min(h // 2, 9) * S, fill=col)
                imgs[k] = PTk.PhotoImage(im.resize((w, h), PImage.LANCZOS), master=d)
            return imgs[k]

        def pill(parent, text, cmd, on=False):
            """둥근 단추 하나 — 고른 것은 파랑, 마우스를 올리면 조금 밝게."""
            w = tk.Label(parent, text=text, bg=DK["bg"], fg="#fff" if on else DK["fg"], font=F, cursor="hand2", bd=0)
            w.on = on
            if fnt is not None:
                pw, ph = fnt.measure(text) + 24, fnt.metrics("linespace") + 12
                w.paint = lambda col: w.configure(image=rimg(pw, ph, col), compound="center")
            else:                                          # 그림을 못 쓰면 네모 단추
                w.configure(padx=11, pady=5)
                w.paint = lambda col: w.configure(bg=col)
            w.paint(DK["on"] if on else DK["pill"])
            w.bind("<Button-1>", lambda e: cmd())
            w.bind("<Enter>", lambda e: w.paint(DK["on"] if w.on else DK["hov"]))
            w.bind("<Leave>", lambda e: w.paint(DK["on"] if w.on else DK["pill"]))
            w.pack(side="left", padx=(0, 6), pady=3)
            return w

        def row(name, key, opts, cur, setter, fmt=str):
            """한 줄: 이름 + 단추들. opts = [(값, 글)] — 지금 값이 목록에 없으면 맨 뒤에 붙여 보여 준다 (fmt 로 글을 만듦)."""
            rows[0] += 1
            tk.Label(box, text=name, bg=DK["bg"], fg=DK["dim"], font=F, anchor="w").grid(row=rows[0], column=0, sticky="nw", padx=(0, 18), pady=(6, 0))
            fr = tk.Frame(box, bg=DK["bg"])
            fr.grid(row=rows[0], column=1, sticky="w")
            if cur is not None and cur not in [v for v, _ in opts]:
                opts = list(opts) + [(cur, fmt(cur))]
            ws = {}

            def pick(v):
                for v_, w_ in ws.items():
                    w_.on = v_ == repr(v)
                    w_.paint(DK["on"] if w_.on else DK["pill"])
                    w_.configure(fg="#fff" if w_.on else DK["fg"])
                setter(v)
            for v, t in opts:
                ws[repr(v)] = pill(fr, t, lambda v=v: pick(v), repr(v) == repr(cur))
            groups[key] = (ws, pick)
            return fr

        def done(msg):
            status.configure(text=msg)
            hold[0] = time.time() + 5

        def put(msg, **kv):
            cfg.update(kv)
            save_cfg_items(kv)
            done(msg)

        def set_cols(v):
            put("한 줄에 %d개" % v, cols=v)
            st["relayout"] = True

        def set_ratio(v):
            put("칸 비율 %d:%d" % tuple(v), ratio=list(v))
            st["relayout"] = True

        def set_mon(ms=None, q=None):
            old = st.get("mon") or {}
            m_ = {"ms": int(ms or old.get("ms") or 500), "q": int(q or old.get("q") or 55)}
            if st["sock"]:
                try:
                    with slock:
                        send_msg(st["sock"], T_MON, json.dumps(m_).encode("utf-8"))
                    st["mon"] = m_
                    done("미리보기 %s · 게임 PC 전부에 적용" % ("초당 %g장" % (1000 / m_["ms"]) if ms else "화질 %d%%" % m_["q"]))
                except Exception:
                    done("중계와 끊겨 있어 미리보기 설정을 못 보냈습니다")

        def set_hot_off(v):
            put("단축키 " + ("끔" if v else "켬"), hotkeys_off=v)
            mk.set(hk, v)

        mon = st.get("mon") or {}
        row("한 줄에", "cols", [(n, "%d개" % n) for n in (3, 4, 5, 6, 7, 8, 10)], int(cfg.get("cols") or 6), set_cols, lambda v: "%d개" % v)
        row("칸 비율", "ratio", [([16, 9], "16:9"), ([16, 10], "16:10"), ([4, 3], "4:3"), ([17, 12], "17:12")],
            [int(x) for x in (cfg.get("ratio") or [16, 9])[:2]], set_ratio, lambda v: "%d:%d" % tuple(v))
        row("미리보기", "mon_ms", [(1000, "초당 1장"), (500, "초당 2장"), (200, "초당 5장"), (100, "초당 10장")],
            int(mon.get("ms") or 500), lambda v: set_mon(ms=v), lambda v: "초당 %g장" % round(1000 / v, 1))
        row("미리보기 화질", "mon_q", [(35, "가볍게"), (55, "보통"), (75, "선명"), (90, "최고")],
            int(mon.get("q") or 55), lambda v: set_mon(q=v), lambda v: "%d%%" % v)
        row("영상", "vid_fps", [(60, "초당 60장"), (45, "초당 45장"), (30, "초당 30장")],
            int(cfg.get("vid_fps") or 60), lambda v: put("영상 초당 %d장 — 다음에 여는 화면부터" % v, vid_fps=v), lambda v: "초당 %d장" % v)
        row("화질", "vid_kbps", [(10000, "가볍게 (10Mbps)"), (15000, "보통 (15Mbps)"), (25000, "좋음 (25Mbps)"), (40000, "최고 (40Mbps)")],
            int(cfg.get("vid_kbps") or 15000), lambda v: put("화질 %dMbps — 다음에 여는 화면부터" % (v // 1000), vid_kbps=v),
            lambda v: "지금 (%gMbps)" % round(v / 1000, 1))
        row("화면 크기", "vid_w", [(0, "원래 크기"), (1920, "1920"), (1600, "1600 (가장 빠르게)")],
            int(cfg.get("vid_w") or 0), lambda v: put("화면 크기 %s — 다음에 여는 화면부터" % (v or "원래"), vid_w=v))
        row("연결", "udp_vid", [(True, "PC 마다 직접"), (False, "허브 경유")],
            cfg.get("udp_vid", True) is not False, lambda v: put("연결: " + ("PC 마다 직접" if v else "허브 경유") + " — 다음에 여는 화면부터", udp_vid=v))
        fr = row("단축키", "hot_off", [(False, "켜기"), (True, "끄기")], bool(cfg.get("hotkeys_off")), set_hot_off)
        pill(fr, "단축키 바꾸기…", lambda: hotkey_dialog())

        rows[0] += 1                                       # 캡처 저장 위치
        tk.Label(box, text="캡처 저장", bg=DK["bg"], fg=DK["dim"], font=F, anchor="w").grid(row=rows[0], column=0, sticky="nw", padx=(0, 18), pady=(6, 0))
        cf = tk.Frame(box, bg=DK["bg"])
        cf.grid(row=rows[0], column=1, sticky="w")
        cap_l = tk.Label(cf, text=cap_dir(cfg), bg=DK["bg"], fg=DK["fg"], font=FS, anchor="w", wraplength=430, justify="left")
        cap_l.pack(anchor="w", pady=(6, 2))
        cb = tk.Frame(cf, bg=DK["bg"])
        cb.pack(anchor="w")

        def cap_set(p_):
            cd_ = "" if p_ == cap_dir({}) else p_          # 처음 위치면 비워 둔다 (사진 폴더가 바뀌어도 따라가게)
            put("캡처 저장 위치를 바꿨습니다", cap_dir=cd_)
            cap_l.configure(text=cap_dir(cfg))

        def cap_pick():
            from tkinter import filedialog
            p_ = filedialog.askdirectory(parent=d, title="캡처를 저장할 폴더", initialdir=cap_dir(cfg), mustexist=False)
            if p_:
                cap_set(os.path.normpath(p_))

        def cap_open():
            try:
                os.makedirs(cap_dir(cfg), exist_ok=True)
                os.startfile(cap_dir(cfg))
            except Exception as ex:
                messagebox.showwarning("캡처", "폴더를 열 수 없습니다: %s" % ex, parent=d)
        pill(cb, "폴더 바꾸기…", cap_pick)
        pill(cb, "폴더 열기", cap_open)

        rows[0] += 1                                       # 설정 백업 (12-21: 바꾸기 전 모습 최근 5개)
        tk.Label(box, text="설정 백업", bg=DK["bg"], fg=DK["dim"], font=F, anchor="w").grid(row=rows[0], column=0, sticky="nw", padx=(0, 18), pady=(6, 0))
        bf = tk.Frame(box, bg=DK["bg"])
        bf.grid(row=rows[0], column=1, sticky="w")

        def bak_restore():
            lst = cfg_backups()
            if not lst:
                messagebox.showinfo("설정 백업", "아직 백업이 없습니다 — 설정을 바꾸면 바꾸기 전 모습이 자동으로 남습니다 (최근 5개).", parent=d)
                return
            w_ = tk.Toplevel(d, bg=DK["bg"])
            w_.title("설정 되돌리기")
            w_.transient(d)
            w_.resizable(False, False)
            tk.Label(w_, text="되돌릴 때를 고르세요 — 지금 설정도 먼저 백업해 둡니다.", bg=DK["bg"], fg=DK["fg"], font=F).pack(anchor="w", padx=16, pady=(14, 8))
            for f in lst:
                try:
                    with open(f, encoding="utf-8-sig") as fp:
                        dj = json.load(fp)
                    n_ = sum(1 for x in (dj.get("spots") or []) if x)
                    t_ = os.path.basename(f)[9:24]
                    lab = "%s-%s-%s %s:%s   자리 단추 %d개 · 한 줄 %s칸" % (t_[0:4], t_[4:6], t_[6:8], t_[9:11], t_[11:13], n_, dj.get("cols", "?"))
                except Exception:
                    continue
                r_ = tk.Frame(w_, bg=DK["bg"])
                r_.pack(fill="x", padx=16, pady=2)
                pill(r_, lab, lambda f=f: bak_apply(f, w_))
            pill_btn(w_, "취소", w_.destroy).pack(anchor="e", padx=16, pady=(8, 14))
            w_.grab_set()

        def bak_apply(f, w_):
            if not messagebox.askyesno("설정 되돌리기", "이 때의 설정으로 되돌리고 바둑판을 다시 켭니다.\n(지금 설정은 백업해 둡니다)", parent=w_):
                return
            try:
                cfg_backup(True)
                with open(f, encoding="utf-8-sig") as fp:
                    dj = json.load(fp)
                dj["spots_restored"] = True
                with open(CFG_PATH, "w", encoding="utf-8") as fp:
                    json.dump(dj, fp, ensure_ascii=False, indent=2)
                log("설정 되돌림", os.path.basename(f))
                __import__("subprocess").Popen([sys.executable, os.path.abspath(__file__)] + sys.argv[1:], cwd=HERE,
                                 creationflags=0x00000008 | 0x00000200, close_fds=True)
            except Exception as ex:
                messagebox.showwarning("설정 되돌리기", "되돌리지 못했습니다: %s" % ex, parent=w_)
                return
            os._exit(0)

        def bak_open():
            try:
                os.makedirs(CFG_BAK_DIR, exist_ok=True)
                os.startfile(CFG_BAK_DIR)
            except Exception as ex:
                messagebox.showwarning("설정 백업", "폴더를 열 수 없습니다: %s" % ex, parent=d)
        pill(bf, "되돌리기…", bak_restore)
        pill(bf, "백업 폴더 열기", bak_open)
        tk.Label(bf, text="바꾸기 전 모습 최근 5개 자동", bg=DK["bg"], fg=DK["dim"], font=FS).pack(side="left", padx=(4, 0))
        pill(cb, "처음 위치로", lambda: cap_set(cap_dir({})))

        rows[0] += 1
        tk.Label(box, text="누르면 바로 적용됩니다. 미리보기는 게임 PC 전부에, 영상·화질·크기·연결은 다음에 여는 화면부터.",
                 bg=DK["bg"], fg=DK["dim"], font=FS, anchor="w", wraplength=560, justify="left").grid(
            row=rows[0], column=0, columnspan=2, sticky="w", pady=(14, 0))
        d.groups, d.imgs = groups, imgs                    # 시험용 · 둥근 단추 그림이 지워지지 않게
        d.protocol("WM_DELETE_WINDOW", lambda: (view.update(dlg=None), d.destroy()))
        d.bind("<Escape>", lambda e: (view.update(dlg=None), d.destroy()))
        if tab == "hot":
            hotkey_dialog()
        else:
            d.focus_force()
        return d

    def hotkey_dialog():
        """단축키 표 — 줄을 두 번 누르면 키 바꾸기 · [적용] 을 누르면 바로 바뀐다."""
        from tkinter import ttk
        if view.get("hkdlg"):
            try:
                view["hkdlg"].destroy()
            except Exception:
                pass
        F, FB = ("맑은 고딕", 11), ("맑은 고딕", 11, "bold")
        d = tk.Toplevel(root)
        view["hkdlg"] = d
        d.title("단축키")
        d.configure(bg=DK["bg"])
        d.transient(root)
        d.resizable(False, False)
        pg = tk.Frame(d, bg=DK["bg"], padx=18, pady=14)
        pg.pack(fill="both", expand=True)
        # ── 단축키 ──
        work = {a: {"k": list(v["k"]) if v["k"] else None, "use": v["use"]} for a, v in hk.items()}
        titles = {a: t for a, t, _ in HOTKEYS}
        tk.Label(pg, text="단축키", bg=DK["bg"], fg=DK["fg"], font=("맑은 고딕", 16, "bold")).pack(anchor="w", pady=(0, 8))
        sty = ttk.Style(d)
        sty.configure("Hot.Treeview", font=F, rowheight=32, background=MVC["btn"], fieldbackground=MVC["btn"],
                      foreground=DK["fg"], borderwidth=0)                     # 12-21 설정 창과 같은 문뷰 색
        sty.map("Hot.Treeview", background=[("selected", MVC["acc"])], foreground=[("selected", "#fff")])
        sty.configure("Hot.Treeview.Heading", font=FB, foreground="#000")
        tv = ttk.Treeview(pg, columns=("use", "act", "key"), show="headings", height=len(HOTKEYS) + 1,
                          style="Hot.Treeview", selectmode="browse")
        for c, t, w in (("use", "사용", 60), ("act", "동작", 470), ("key", "단축키", 230)):
            tv.heading(c, text=t)
            tv.column(c, width=w, anchor="center" if c != "act" else "w")
        tv.pack()
        wait = [None]

        def fill():
            for a, _, _ in HOTKEYS:
                v = work[a]
                key = "키를 누르세요… (Esc 취소)" if wait[0] == a else (v["k"][2] if v["k"] else "(없음)")
                vals = ("☑" if v["use"] else "☐", titles[a], key)
                if tv.exists(a):
                    tv.item(a, values=vals)
                else:
                    tv.insert("", "end", iid=a, values=vals)
            tv.item("dblclick", values=("☑", "1:1 제어창 열기", "마우스 두 번 클릭")) if tv.exists(
                "dblclick") else tv.insert("", 0, iid="dblclick", values=("☑", "1:1 제어창 열기", "마우스 두 번 클릭"))

        def grab(a=None):
            a = a or (tv.selection() or [None])[0]
            if a and a in work:
                wait[0] = a
                fill()
                d.focus_force()

        def on_click(e):
            row, col = tv.identify_row(e.y), tv.identify_column(e.x)
            if row in work and col == "#1":                # 사용 칸을 누르면 켜고 끄기
                work[row]["use"] = not work[row]["use"]
                fill()
                return "break"

        def on_key(e):
            a = wait[0]
            if not a:
                return
            vk = e.keycode
            if vk in MOD_KEYS:
                return "break"
            wait[0] = None
            if vk != 0x1B:
                mods = cur_mods()
                work[a]["k"] = [vk, mods, hk_name(vk, mods)]
                for b in work:                             # 같은 키가 다른 동작에 있으면 그쪽은 지운다 (열기·닫기·바둑판 복귀는 같아도 됨 — ` 하나로 닫기→내리기→복귀)
                    if b != a and work[b]["k"] and work[b]["k"][:2] == [vk, mods] and not {a, b} <= {"open", "close", "board"}:
                        work[b]["k"] = None
            fill()
            return "break"

        def clear_key():
            a = (tv.selection() or [None])[0]
            if a in work:
                work[a]["k"] = None
                fill()

        def reset_keys():
            for a, _, dflt in HOTKEYS:
                work[a] = {"k": list(dflt) if dflt else None, "use": True}
            fill()

        tv.bind("<Button-1>", on_click)
        tv.bind("<Double-Button-1>", lambda e: grab(tv.identify_row(e.y)))
        d.bind("<KeyPress>", on_key)
        row = tk.Frame(pg, bg=DK["bg"])
        row.pack(fill="x", pady=(10, 0))
        pill_btn(row, "키값 초기화", reset_keys).pack(side="right", padx=3)
        pill_btn(row, "키 지우기", clear_key).pack(side="right", padx=3)
        pill_btn(row, "키 바꾸기", grab).pack(side="right", padx=3)
        tk.Label(pg, text="※ 줄을 두 번 누르면 키를 바꿀 수 있습니다 (Ctrl·Shift·Alt 같이 눌러도 됨).  ` 키는 Esc 아래 키\n"
                          "※ 바둑판, 1:1 일반 창, Moonlight 화면 어디서든 같은 키로 동작합니다",
                 bg=DK["bg"], fg=DK["dim"], font=("맑은 고딕", 10), justify="left").pack(anchor="w", pady=(8, 0))
        fill()


        def apply():
            hk.clear()
            hk.update(work)
            cfg.update(hotkeys=work)
            save_cfg_items({"hotkeys": work})
            mk.set(hk, bool(cfg.get("hotkeys_off")))
            view["hkdlg"] = None
            d.destroy()
            status.configure(text="단축키를 바꿨습니다")
            hold[0] = time.time() + 5

        bot = tk.Frame(pg, bg=DK["bg"])
        bot.pack(side="bottom", fill="x", pady=(14, 0))
        pill_btn(bot, "취소", lambda: (view.update(hkdlg=None), d.destroy()), padx=22).pack(side="right", padx=4)
        pill_btn(bot, "적용", apply, col=MVC["acc"], fg="#fff", font=("맑은 고딕", 10, "bold"), padx=22).pack(side="right", padx=4)
        d.protocol("WM_DELETE_WINDOW", lambda: (view.update(hkdlg=None), d.destroy()))
        d.focus_force()
        return d

    def warm_stop_quiet():
        try:
            big_close()
        except Exception:
            pass

    def update_all():
        from tkinter import messagebox
        with lock:
            ags = [a for a in st["agents"] if a["online"]]
        can = [a for a in ags if ver_tuple(a.get("ver")) >= ver_tuple(UPDATE_MIN)]
        if not st["sock"]:
            messagebox.showwarning("모두 업데이트", "서버 PC 와 연결이 잠깐 끊겼어요.\n잠시 뒤에 다시 눌러 주세요.", parent=root)
            return
        # 베타 사용자가 '집 PC(중계)·게임 PC·bat' 설명을 못 알아들음 → 사람이 말하듯 (12-15 사용자)
        old_ = len(ags) - len(can)
        if not messagebox.askyesno("모두 업데이트",
                                   "지금 바로 모든 PC 를 최신 버전으로 바꿀까요?\n\n"
                                   "가만히 두셔도 30분 안에 PC 마다 알아서 바뀌어요.\n"
                                   "기다리기 싫으시면 [예]를 눌러 주세요. 바로 최신 버전을 받아서\n"
                                   "켜져 있는 PC %d대 모두에 나눠 드릴게요.\n\n"
                                   "바뀌는 동안 PC 칸이 몇 초 꺼졌다가 다시 켜져요. 게임은 그대로예요." % len(ags)
                                   + ("\n\n※ %d대는 너무 옛 버전이라, 그 PC 에서 설치 파일을 한 번 다시 실행해 주셔야 해요." % old_ if old_ else ""),
                                   parent=root):
            return
        try:
            with slock:
                send_msg(st["sock"], T_UPDATE)
        except Exception as e:
            messagebox.showerror("모두 업데이트", "보내지 못했습니다: %r" % e, parent=root)
            return
        status.configure(text="최신 버전을 받아서 나눠 주는 중이에요…")
        hold[0] = time.time() + 30

    def show_update(r):
        from tkinter import messagebox
        if r.get("err"):
            messagebox.showerror("모두 업데이트", r["err"], parent=root)
            return
        vd = ver_disp(r.get("ver", ""))
        if r["sent"]:
            lines = ["최신 버전(%s)으로 바꾸고 있어요!" % vd, "",
                     "PC %d대가 몇 초 뒤에 새 버전으로 다시 켜져요." % len(r["sent"])]
            if r["same"]:
                lines.append("(%d대는 이미 최신이었어요)" % len(r["same"]))
        elif r["old"]:
            lines = ["최신 버전은 %s 이에요." % vd]
        else:
            lines = ["모든 PC 가 이미 최신 버전(%s)이에요." % vd, "따로 바꿀 게 없어요."]
        if r["old"]:
            lines += ["", "아래 PC 는 너무 옛 버전이라 바로 못 바꿨어요.", "그 PC 에서 설치 파일을 한 번 다시 실행해 주세요:"] + ["  · " + n for n in r["old"]]
        if r.get("view"):
            lines += ["", "이 화면도 [확인]을 누르면 새 버전으로 다시 켜져요."]
        messagebox.showinfo("모두 업데이트", "\n".join(lines), parent=root)

    pill_btn(bar, "⬆ 모두 업데이트", update_all, pady=3).pack(side="right", padx=4, pady=3)
    pill_btn(bar, "⚙ 설정", lambda: settings_dialog(), pady=3).pack(side="right", padx=4, pady=3)
    tk.Label(bar, text="버전 " + ver_disp(VERSION), font=("맑은 고딕", 10), bg=bar.cget("bg"),
             fg="#9aa0a6").pack(side="right", padx=(4, 0), pady=2)   # 환경 설정 왼쪽에 버전 끝자리 (최신인지 보기 쉽게)
    status.pack(side="left", fill="x", expand=True)

    # ── 위 메뉴 (리모트티처럼) ──
    menubar = tk.Menu(root)
    m_opt = tk.Menu(menubar, tearoff=0)
    m_opt.add_command(label="설정…", command=lambda: settings_dialog())
    m_opt.add_command(label="단축키…", command=lambda: hotkey_dialog())
    m_opt.add_command(label="번호 정리 (1번부터 겹침 없이)…", command=lambda: renumber_all())
    menubar.add_cascade(label="옵션", menu=m_opt)
    m_view = tk.Menu(menubar, tearoff=0)
    m_view.add_command(label="메인 리스트", command=lambda: show_tab("list"))
    m_view.add_command(label="메인 그룹 (바둑판)", command=lambda: show_tab("grid"))
    menubar.add_cascade(label="보기", menu=m_view)
    root.config(menu=menubar)

    # ── 탭: 메인 리스트 · 메인 그룹 ──
    tab_btn = {}
    for k, t in (("list", "메인 리스트"), ("grid", "메인 그룹")):
        tab_btn[k] = pill_btn(tabbar, t, lambda k=k: show_tab(k), font=("맑은 고딕", 10, "bold"), padx=14)
        tab_btn[k].pack(side="left", padx=(4, 0), pady=3)

    def tab_paint():
        for k, b in tab_btn.items():
            pill_paint(b, MVC["acc"] if k == view["tab"] else MVC["btn"])

    for _k, _b in tab_btn.items():
        _b._t = _b.cget("text")

    def show_tab(name):
        view["tab"] = name
        tab_paint()
        for f in (grid, lst_fr):
            f.pack_forget()
        if name == "list":
            lst_fr.pack(fill="both", expand=True, padx=4, pady=4)
            view["lst_t"] = 0.0
        else:
            grid.pack(fill="both", expand=True, padx=4, pady=4)

    # ── 복사 클릭(칸 위 [복사]·[모두 따라]·[모두 해제]·[복사 클릭 시작])은 12-20 사용자 지시로 없앰 — 자리 단추가 대신한다 ──
    def copy_skip(a):
        """자리 단추 기본 대상에서 빼는 PC — 집 메인 PC(중계, 보통 1번)·지금 이 PC."""
        ad = a.get("addr") or ""
        return ad and (ad == cfg["hub"] or ad == warm["mine"]) or a["id"].upper() == socket.gethostname().upper()

    def send_ev(aid, ev):
        s = st["sock"]
        if not s:
            return
        try:
            with slock:
                send_msg(s, T_INPUT, json.dumps(dict(ev, id=aid)).encode("utf-8"))
        except Exception:
            pass

    # ── 자리 단추 (12-17 사용자): 위 [자리 단추] 로 켜고 끄는 15칸 — 12-20 부터 아래 띠가 아니라 위 줄 오른쪽 [자리 단추] 옆에 (평소엔 숨김, 실수 방지).
    #    · 빈칸을 누르고 큰 창에서 누를 자리를 차례로 누르면(실제로도 눌림) 그 자리들이 그 칸에 등록 → 누르면 고른 PC 들이 같은 화면 비율 자리를 순서대로 동시에
    #    · 명령 칸: 재시작(컴퓨터 다시 켜기)·리니지M 종료(클라 모두 끄기) — 처음엔 없음, 오른쪽 클릭으로 넣는다
    #    · 칸을 끌어 다른 칸에 놓으면 자리가 바뀐다 · 오른쪽 클릭 = 새로 등록·이름 바꾸기·명령 넣기·지우기
    #    대상 = 칸마다 고른 PC (오른쪽 클릭 → 누를 PC 고르기). 안 골랐으면 켜진 PC 모두 (집 메인 PC(1번)·이 PC 는 빼고) ──
    spot = {"list": spot_norm(cfg.get("spots")), "open": bool(cfg.get("spot_open")), "rec": None, "busy": False,
            "btns": [], "drag": None, "mine": isinstance(cfg.get("spots"), list)}
    msel = {"ids": set(), "anchor": None, "drag": None, "arr": False, "arr_hit": None}   # arr = [칸 옮기기] 켬 (12-21)    # 바둑판에서 Ctrl·Shift·끌기로 고른 PC (12-21 사용자) — 있으면 자리 단추가 이 PC 들만 누른다
    if cfg.get("spots_restored"):                          # [설정 되돌리기] 로 다시 켠 참 — 되돌린 자리 단추를 중계에 올린다
        spot["mine"], spot["force_push"] = True, True
        save_cfg_items({"spots_restored": False})
    spot_fr = tk.Frame(tabbar, bg=MVC["bar"])               # 위 줄 오른쪽 (켰을 때만)
    spot_tg = pill_btn(tabbar, "자리 단추 ▾", lambda: spot_fold(), font=("맑은 고딕", 10, "bold"))
    spot_tg.pack(side="right", padx=2, pady=3)
    SPOT_BG = {"reboot": "#991b1b", "gamequit": "#9a3412"}
    SPOT_GAP_PX = 56                                       # 15번 칸과 [자리 단추] 사이 — 빈칸 하나쯤
    SPOT_COLORS = ["#2563eb", "#16a34a", "#9333ea", "#0891b2", "#b7791f", "#db2777", "#1e3a8a",   # 1~13번 칸마다 다른 색 (12-20 사용자)
                   "#65a30d", "#c026d3", "#0f766e", "#78716c", "#4d7c0f", "#facc15"]          # 파랑·초록·보라·청록·겨자·분홍·남색·연두·자홍·진청록·회갈·올리브·노랑(검은 글씨)

    def spot_color(i, dim=False):
        """칸 i 의 색 — 빈칸은 같은 색을 어둡게 (번호 자리 색은 보이게)."""
        c = SPOT_COLORS[i] if i < len(SPOT_COLORS) else MVC["btn"]
        if not dim:
            return c
        r, g, b = (int(c[k:k + 2], 16) for k in (1, 3, 5))
        return "#%02x%02x%02x" % tuple(int(v * 0.35 + w * 0.65) for v, w in ((r, 0x11), (g, 0x1c), (b, 0x34)))

    def spot_targets(i):
        """칸 i 가 누를 켜진 PC 아이디들과 그 설명."""
        s_ = spot["list"][i] or {}
        with lock:
            if msel["ids"]:                                # 바둑판에서 고른 PC 가 있으면 단추마다 정한 것보다 먼저
                return [a["id"] for a in st["agents"] if a["online"] and a["id"] in msel["ids"]], "바둑판에서 고른 PC"
            if isinstance(s_.get("pcs"), list):
                pcs = set(s_["pcs"])
                return [a["id"] for a in st["agents"] if a["online"] and a["id"] in pcs], "고른 PC"
            return [a["id"] for a in st["agents"] if a["online"] and not copy_skip(a)], "1번(집 메인 PC) 빼고 켜진 PC 모두"

    def spot_save():
        save_cfg_items({"spots": spot["list"]})
        spot["mine"] = True
        spot_send()

    def spot_send():
        """중계에 올림 — 중계가 기억하고 같은 아이디의 다른 바둑판(회사 등)에도 보낸다 (12-18 '아이디가 같으면 자리 단추도 같이')."""
        s = st["sock"]
        if s:
            try:
                with slock:
                    send_msg(s, T_SPOT, json.dumps({"list": spot["list"]}, ensure_ascii=False).encode("utf-8"))
            except Exception as e:
                log("자리 단추 올리기 실패", repr(e)[:120])

    def spot_recv(obj):
        """중계가 기억한 자리 단추를 받음. 중계에 아직 없으면(null) 이 PC 에서 저장한 게 있을 때만 올린다."""
        lst = obj.get("list") if isinstance(obj, dict) else None
        if spot.pop("force_push", False):
            spot_send()
            log("자리 단추: 되돌린 것을 중계에 올림")
            return
        if lst is None:
            if spot["mine"]:
                spot_send()
                log("자리 단추: 중계에 없어 이 바둑판 것을 올림")
            return
        lst = spot_norm(lst)
        if lst == spot["list"]:
            return
        spot["list"] = lst
        save_cfg_items({"spots": lst})
        spot["mine"] = True
        if spot["rec"] and spot["list"][spot["rec"]["i"]] is not None:   # 등록 중이던 칸에 다른 바둑판이 넣음 — 등록은 그만
            spot["rec"] = None
        spot_paint()
        log("자리 단추: 같은 아이디 바둑판에서 받음")

    def spot_look(i):
        """칸 i 의 (글, 바탕색, 글색, 굵게)."""
        rec, s_ = spot["rec"], spot["list"][i]
        if rec and rec["i"] == i:
            return "● 등록 중 %d개 · 끝내기" % len(rec["steps"]), "#ef4444", "#fff", True
        n = " · %d대" % len(spot_targets(i)[0]) if s_ else ""
        if s_ and s_.get("cmd"):
            return "%d %s%s" % (i + 1, s_["name"], n), SPOT_BG[s_["cmd"]], "#fff", True
        if s_:
            return "%d %s%s" % (i + 1, s_["name"] or "단추", n), spot_color(i), "#111" if spot_color(i) == "#facc15" else "#fff", True
        return "%d ＋" % (i + 1), spot_color(i, True), MVC["soft"], False

    def spot_paint():
        spot_tg.configure(text="자리 단추 " + ("▴" if spot["open"] else "▾"))
        pill_paint(spot_tg, MVC["acc"] if spot["open"] else MVC["btn"])
        if not spot["open"]:
            spot_fr.pack_forget()
            return
        if not spot_fr.winfo_manager():
            spot_fr.pack(side="right", padx=(0, SPOT_GAP_PX))   # 오른쪽 [자리 단추] 왼쪽에, 15번과 한 칸쯤 띄워서 (12-20 사용자)
        for w in spot_fr.winfo_children():
            w.destroy()
        spot["btns"] = []
        for i in range(SPOT_N):
            t, bg, fg, bold = spot_look(i)
            b = tk.Label(spot_fr, text=t, font=("맑은 고딕", 10, "bold" if bold else "normal"), fg=fg,
                         cursor="hand2")                      # Label: 누르기·끌기를 직접 받는다 (Button 은 끌다 놓으면 눌림으로 친다)
            pill_paint(b, bg, edge=None, padx=8, pady=3)
            b.bind("<Enter>", lambda e, w=b: spot["drag"] or pill_paint(w, hover=True))
            b.bind("<Leave>", lambda e, w=b: spot["drag"] or pill_paint(w))
            b.bind("<ButtonPress-1>", lambda e, k=i: spot_press(e, k))
            b.bind("<B1-Motion>", spot_drag)
            b.bind("<ButtonRelease-1>", spot_release)
            b.bind("<Button-3>", lambda e, k=i: spot_menu(e, k))
            b.pack(side="left", padx=2, pady=3)
            spot["btns"].append(b)
        spot["fit_w"] = 0
        spot_fit()

    def spot_short(i, lv):
        """좁은 화면에서 칸 글 줄이기 — 1: '· 몇 대' 뺌 · 2: 이름 5자 · 3: 이름 3자."""
        t = spot_look(i)[0]
        if lv < 1 or t.startswith("●"):
            return t
        if t.endswith("대") and " · " in t:
            t = t.rsplit(" · ", 1)[0]
        if lv >= 2 and " " in t:
            no, nm = t.split(" ", 1)
            k = 5 if lv == 2 else 3
            t = no + " " + (nm[:k] + "…" if len(nm) > k else nm)
        return t

    def spot_fit(e=None):
        """15칸이 위 줄에 다 들어가게 — 모자라면 글을 줄인다 (12-20 10 → 15칸, 좁은 화면에서 왼쪽 칸이 잘렸다)."""
        if not spot["open"] or not spot["btns"]:
            return
        tw = tabbar.winfo_width()
        if tw < 300 or tw == spot.get("fit_w"):
            return
        spot["fit_w"] = tw
        avail = tw - SPOT_GAP_PX - sum(w.winfo_reqwidth() + 8 for w in tabbar.winfo_children() if w is not spot_fr and w.winfo_manager())
        for lv in range(4):
            for i, b in enumerate(spot["btns"]):
                b.configure(text=spot_short(i, lv))
                pill_paint(b, padx=8 if lv < 2 else 4)
            spot_fr.update_idletasks()
            if spot_fr.winfo_reqwidth() <= avail:
                break

    tabbar.bind("<Configure>", spot_fit, add="+")           # 창 크기를 바꾸면 다시 맞춤

    def spot_fold():
        spot["open"] = not spot["open"]
        save_cfg_items({"spot_open": spot["open"]})
        spot_paint()

    def spot_say(t, sec=4):
        status.configure(text=t)
        hold[0] = time.time() + sec

    def spot_at(e):
        """마우스 아래 칸 번호 (없으면 None)."""
        w = root.winfo_containing(e.x_root, e.y_root)
        return next((i for i, b in enumerate(spot["btns"]) if b is w), None)

    def spot_press(e, i):
        spot["drag"] = {"src": i, "x": e.x_root, "y": e.y_root, "on": False, "dst": i}

    def spot_drag(e):
        d = spot["drag"]
        if not d or spot["rec"] or spot["busy"]:
            return
        if not d["on"] and abs(e.x_root - d["x"]) + abs(e.y_root - d["y"]) < 8:
            return
        d["on"] = True
        j = spot_at(e)
        d["dst"] = d["src"] if j is None else j
        for k, b in enumerate(spot["btns"]):                # 집은 칸은 주황 테두리, 놓을 칸은 주황
            t, bg, fg, _ = spot_look(k)
            b.configure(fg=fg)
            pill_paint(b, MVC["acc"] if k == d["dst"] and k != d["src"] else bg, edge=MVC["moon"] if k == d["src"] else None)
        spot_fr.configure(cursor="fleur")

    def spot_release(e):
        d, spot["drag"] = spot["drag"], None
        spot_fr.configure(cursor="")
        if not d:
            return
        if d["on"]:
            if d["dst"] != d["src"]:
                spot["list"] = spot_move(spot["list"], d["src"], d["dst"])
                spot_save()
                log("자리 단추 옮김", d["src"] + 1, "→", d["dst"] + 1)
                spot_say("%d번 칸을 %d번 자리로 옮겼습니다" % (d["src"] + 1, d["dst"] + 1))
            spot_paint()
        elif spot_at(e) == d["src"]:                       # 끌지 않고 그 칸에서 뗌 = 누름
            spot_click(d["src"])

    def spot_rec_start(i):
        from tkinter import messagebox
        if spot["busy"] or spot["rec"]:
            return
        if not big["win"]:
            messagebox.showinfo("자리 단추", "먼저 누를 PC 하나를 크게 띄우세요 (바둑판 칸을 누르면 큰 창이 열립니다).\n"
                                "그 다음 이 칸을 누르고, 큰 창에서 누를 자리를 차례로 누른 뒤 이 칸을 다시 누르면 등록됩니다.", parent=root)
            return
        old = spot["list"][i]
        spot["rec"] = {"i": i, "steps": [], "t": 0.0, "name": old["name"] if old and not old.get("cmd") else ""}
        spot_say("등록 중 — 큰 창에서 누를 자리를 차례로 누르세요 (실제로도 눌립니다). 다 했으면 빨간 칸을 다시 누르세요.", 30)
        spot_paint()

    def spot_rec_end():
        from tkinter import simpledialog
        rec, spot["rec"] = spot["rec"], None
        if not rec["steps"]:
            spot_say("등록 취소 — 큰 창에서 누른 자리가 없습니다")
            spot_paint()
            return
        nm = simpledialog.askstring("자리 단추", "단추 이름 (예: 용의던전)", initialvalue=rec["name"] or "단추 %d" % (rec["i"] + 1), parent=root)
        if nm is None:
            spot_say("등록 취소")
        else:
            old = spot["list"][rec["i"]] or {}
            spot["list"][rec["i"]] = dict({"name": nm.strip()[:20], "steps": rec["steps"]},
                                          **({"pcs": old["pcs"]} if isinstance(old.get("pcs"), list) else {}))   # 고른 PC 는 그대로
            spot_save()
            log("자리 단추 등록", rec["i"] + 1, nm, rec["steps"])
            spot_say("'%s' 등록됨 — 자리 %d개" % (nm.strip(), len(rec["steps"])))
        spot_paint()

    def spot_click(i):
        rec = spot["rec"]
        if rec:
            if rec["i"] == i:
                spot_rec_end()
            else:
                spot_say("먼저 빨간 칸(등록 중)을 눌러 등록을 끝내세요")
            return
        if spot["list"][i]:
            spot_run(i)
        else:
            spot_rec_start(i)

    def spot_run(i):
        from tkinter import messagebox
        if spot["busy"]:
            if messagebox.askyesno("자리 단추", "앞 단추를 차례로 누르는 중입니다.\n멈출까요?", parent=root):
                spot["stop"] = True
                spot_say("멈추는 중…")
            return
        s_ = spot["list"][i]
        ids, how = spot_targets(i)
        if not ids:
            messagebox.showinfo("자리 단추", "누를 PC 가 없습니다 — 고른 PC 가 모두 꺼져 있거나 하나도 안 골랐습니다.\n"
                                "칸을 오른쪽 클릭 → '누를 PC 고르기' 에서 고르세요.", parent=root)
            return
        with lock:
            ag_ = {a["id"]: a for a in st["agents"]}
        names = ", ".join(ag_[k]["name"] if k in ag_ else k for k in ids[:8]) + (" 외 %d대" % (len(ids) - 8) if len(ids) > 8 else "")
        cmd = s_.get("cmd")
        if cmd and how == "바둑판에서 고른 PC":           # 12-22 사용자 '재시작 눌러도 전부 재시작 안 한다' — 바둑판에 고른 칸이 남아 있으면 그 PC 만 갔다
            with lock:
                all_ = [a["id"] for a in st["agents"] if a["online"] and not copy_skip(a)]
            if len(all_) > len(ids):
                r = messagebox.askyesnocancel("자리 단추", "'%s' 을(를) 어디에 보낼까요?\n\n"
                                              "예 → 켜진 PC 전부 %d대 (1번 집 메인 PC 는 빼고)\n"
                                              "아니요 → 바둑판에서 고른 %d대만 (%s)" % (s_["name"], len(all_), len(ids), names), parent=root)
                if r is None:
                    return
                if r:
                    ids, how = all_, "1번(집 메인 PC) 빼고 켜진 PC 모두"
                    names = ", ".join(ag_[k]["name"] if k in ag_ else k for k in ids[:8]) + (" 외 %d대" % (len(ids) - 8) if len(ids) > 8 else "")
        if cmd:
            old = [k for k in ids if k in ag_ and ver_tuple(ag_[k].get("ver")) < ver_tuple(SPOT_CMD_VER)]
            warn = {"reboot": "컴퓨터를 다시 켭니다 — 켜져 있는 게임도 모두 꺼집니다.\n자동 로그인이 안 된 PC 는 로그인 화면에서 멈춥니다.",
                    "gamequit": "그 PC 들의 리니지M 클라를 모두 끕니다."}[cmd]
            q = "'%s' — %d대\n(%s: %s)\n\n%s" % (s_["name"], len(ids), how, names, warn)
            if old:
                q += "\n\n옛 버전 %d대는 이 명령을 모릅니다 (업데이트하면 됨)." % len(old)
            if not messagebox.askyesno("자리 단추", q, icon="warning", default="no", parent=root):
                return
            for k in ids:
                send_ev(k, {"t": cmd})
            log("자리 단추 명령", i + 1, cmd, len(ids), "대", how)
            spot_say("'%s' 보냄 (%d대)" % (s_["name"], len(ids)), 6)
            return
        secs = sum(g for _, _, _, g in s_["steps"]) + (SPOT_SPAN if len(ids) > 1 else 0)
        if not messagebox.askyesno("자리 단추", "'%s' 를 %d대에서 누를까요?\n(%s: %s)\n\nPC 마다 0~%.0f초 안에서 조금씩 다른 때에 누릅니다.\n자리 %d개 · 다 누르기까지 %.0f초 안\n(누르는 중에 자리 단추를 다시 누르면 멈출 수 있습니다)" % (
                s_["name"], len(ids), how, names, SPOT_SPAN, len(s_["steps"]), secs + 1), parent=root):
            return
        spot["busy"], spot["stop"] = True, False
        log("자리 단추 누름", i + 1, s_["name"], len(ids), "대", how, "0~%.0f초 안 랜덤" % SPOT_SPAN)
        spot_say("'%s' 누르는 중… (0/%d대)" % (s_["name"], len(ids)), 600)

        def go():
            n = 0
            try:
                n = spot_play(s_["steps"], ids, send_ev, stop=lambda: spot["stop"],
                              on_pc=lambda k, t: root.after(0, lambda: spot_say("'%s' 누르는 중… (%d/%d대)" % (s_["name"], k, t), 600)))
            finally:
                spot["busy"] = False
                stopped = spot["stop"]
                log("자리 단추", "멈춤" if stopped else "다 누름", i + 1, s_["name"], "누른 횟수", n)
                root.after(0, lambda: spot_say("'%s' %s (%d대)" % (s_["name"], "멈췄습니다" if stopped else "다 눌렀습니다", len(ids))))
        threading.Thread(target=go, daemon=True).start()

    def spot_menu(e, i):
        from tkinter import simpledialog, messagebox
        if spot["rec"] or spot["busy"]:
            return
        s_ = spot["list"][i]
        m = tk.Menu(root, tearoff=0)

        def rename():
            nm = simpledialog.askstring("자리 단추", "단추 이름", initialvalue=s_["name"], parent=root)
            if nm is not None and nm.strip():
                s_["name"] = nm.strip()[:20]
                spot_save()
                spot_paint()

        def put(cmd):
            spot["list"][i] = dict({"name": SPOT_CMD[cmd], "cmd": cmd},
                                   **({"pcs": s_["pcs"]} if s_ and isinstance(s_.get("pcs"), list) else {}))
            spot_save()
            spot_paint()

        def clear():
            if messagebox.askyesno("자리 단추", "%d번 '%s' 칸을 비울까요?" % (i + 1, s_["name"]), parent=root):
                spot["list"][i] = None
                spot_save()
                spot_paint()
        m.add_command(label="누를 자리 새로 등록", command=lambda: spot_rec_start(i))
        m.add_command(label="재시작 넣기", command=lambda: put("reboot"))
        m.add_command(label="리니지M 종료 넣기", command=lambda: put("gamequit"))
        if s_:
            m.add_separator()
            m.add_command(label="누를 PC 고르기…", command=lambda: spot_pick(i))
            m.add_command(label="이름 바꾸기", command=rename)
            m.add_command(label="비우기", command=clear)
        m.tk_popup(e.x_root, e.y_root)

    def spot_pick(i):
        """칸 i 가 누를 PC 를 체크로 고른다 (12-20 사용자: 1번 단추는 2·3·4번, 2번 단추는 5·6번처럼).
        처음엔 '기본' — 1번(집 메인 PC)·이 PC 빼고 모두. 저장하면 고른 PC 만 누른다."""
        s_ = spot["list"][i]
        if not s_:
            return
        with lock:
            ags = sorted(st["agents"], key=lambda a: (not a["no"], a["no"] or 0, a["name"]))
            ags = [dict(a) for a in ags]
        if not ags:
            spot_say("등록된 PC 가 없습니다")
            return
        pcs = set(s_["pcs"]) if isinstance(s_.get("pcs"), list) else None
        d = tk.Toplevel(root, bg=DK["bg"])
        d.title("%d번 '%s' — 누를 PC 고르기" % (i + 1, s_["name"]))
        d.transient(root)
        d.resizable(False, False)
        tk.Label(d, text="이 단추를 누르면 고른(체크한) PC 들만 함께 누릅니다.", bg=DK["bg"], fg=DK["fg"],
                 font=("맑은 고딕", 10)).pack(anchor="w", padx=12, pady=(10, 0))
        tk.Label(d, text="고르는 법 (윈도우 폴더에서 파일 고르듯): 체크 칸 클릭 = 그 PC 만 켜기/끄기 · 이름 클릭 = 그 PC 하나만 · "
                         "Ctrl+클릭 = 하나씩 더하기/빼기 · Shift+클릭 = 사이 전부 · 끌기 = 네모 안 전부 (Ctrl+끌기 = 더하기) · Ctrl+A = 1번 빼고 전부",
                 bg=DK["bg"], fg=DK["dim"], font=("맑은 고딕", 9), justify="left", wraplength=800).pack(anchor="w", padx=12, pady=(2, 4))
        rows = (len(ags) + 2) // 3                         # 세 줄로 나눠 세로로 채운다 (번호 순서대로 위→아래)
        CW, CH = 270, 28
        cv = tk.Canvas(d, width=CW * 3, height=CH * rows, bg=DK["bg"], highlightthickness=0)
        cv.pack(padx=12, pady=4)
        cnt = tk.Label(d, bg=DK["bg"], fg=DK["fg"], font=("맑은 고딕", 10, "bold"))
        cnt.pack(anchor="w", padx=12)
        on = {a["id"]: (a["id"] in pcs) if pcs is not None else not copy_skip(a) for a in ags}
        pick = {"anchor": None, "press": None, "base": None, "band": None}

        def cell_xy(k):
            return (k // rows) * CW, (k % rows) * CH

        def hit(x, y):
            c, r = int(x // CW), int(y // CH)
            k = c * rows + r
            if 0 <= c < 3 and 0 <= r < rows and k < len(ags):
                return k, (x - c * CW) < 28                # 왼쪽 체크 칸 자리인지
            return None, False

        def paint_():
            cv.delete("cell")
            for k, a in enumerate(ags):
                x, y = cell_xy(k)
                o = on[a["id"]]
                if o and _PI is not None:                  # 고른 PC = 둥근 산호색 칸 (문뷰 단추와 같은 모양)
                    cv.create_image(x + 1, y + 1, image=pill_img(CW - 4, CH - 3, "#4a2a2e", MVC["acc"]), anchor="nw", tags="cell")
                elif o:
                    cv.create_rectangle(x + 1, y + 1, x + CW - 3, y + CH - 2, fill="#4a2a2e", outline=MVC["acc"], tags="cell")
                cv.create_text(x + 14, y + CH / 2, text="☑" if o else "☐", fill=MVC["acc"] if o else DK["dim"],
                               font=("맑은 고딕", 12), tags="cell")
                t = ("%d " % a["no"] if a["no"] else "") + a["name"][:18] + ("" if a["online"] else " (꺼짐)")
                if copy_skip(a):
                    t += " ⚠집 메인/이 PC"
                cv.create_text(x + 30, y + CH / 2, text=t, anchor="w", font=("맑은 고딕", 10), tags="cell",
                               fill=("#fff" if o else DK["fg"]) if a["online"] else "#888")
            cv.tag_raise("band")
            cnt.configure(text="고른 PC %d대 / 전체 %d대" % (sum(on.values()), len(ags)))

        def press(e):
            k, onbox = hit(e.x, e.y)
            pick.update(press=(e.x, e.y, k, onbox, e.state), base=dict(on), band=None)

        def motion(e):
            p = pick["press"]
            if not p:
                return
            x0, y0 = p[0], p[1]
            if pick["band"] is None and abs(e.x - x0) + abs(e.y - y0) < 6:
                return
            if pick["band"] is None:                       # 끌기 = 네모 그려 고르기
                pick["band"] = cv.create_rectangle(x0, y0, e.x, e.y, outline="#6ea8ff", dash=(3, 2), tags="band")
            cv.coords(pick["band"], x0, y0, e.x, e.y)
            lx, hx = sorted((x0, e.x))
            ly, hy = sorted((y0, e.y))
            for k, a in enumerate(ags):
                x, y = cell_xy(k)
                inside = x < hx and x + CW - 3 > lx and y < hy and y + CH - 2 > ly
                on[a["id"]] = (pick["base"][a["id"]] or inside) if p[4] & 4 else inside
            paint_()

        def release(e):
            p, pick["press"] = pick["press"], None
            if not p:
                return
            if pick["band"] is not None:
                cv.delete("band")
                pick["band"] = None
                paint_()
                return
            k, onbox, stt = p[2], p[3], p[4]
            shift, ctrl = stt & 1, stt & 4
            if k is None:                                  # 빈 곳 클릭 = 모두 풀기 (폴더와 같음, Ctrl 이면 그대로)
                if not ctrl:
                    for a in ags:
                        on[a["id"]] = False
                paint_()
                return
            aid = ags[k]["id"]
            if shift and pick["anchor"] is not None:       # Shift = 마지막으로 누른 PC 부터 여기까지 (Ctrl+Shift = 더하기)
                lo, hi = sorted((pick["anchor"], k))
                for j, a in enumerate(ags):
                    if lo <= j <= hi:
                        on[a["id"]] = True
                    elif not ctrl:
                        on[a["id"]] = False
            elif onbox or ctrl:                            # 체크 칸 · Ctrl = 그 PC 만 켜기/끄기 (예전 방식)
                on[aid] = not on[aid]
                pick["anchor"] = k
            else:                                          # 이름 클릭 = 그 PC 하나만
                for a in ags:
                    on[a["id"]] = a["id"] == aid
                pick["anchor"] = k
            paint_()
        cv.bind("<ButtonPress-1>", press)
        cv.bind("<B1-Motion>", motion)
        cv.bind("<ButtonRelease-1>", release)
        paint_()
        bar_ = tk.Frame(d, bg=DK["bg"])
        bar_.pack(fill="x", padx=12, pady=(6, 10))
        BB = lambda t, fn: pill_btn(bar_, t, fn, padx=10).pack(side="left", padx=3)

        def set_all(v):
            for a in ags:
                on[a["id"]] = v and not copy_skip(a)
            paint_()
        d.bind("<Control-a>", lambda e: set_all(True))
        d.bind("<Control-A>", lambda e: set_all(True))

        def save(default=False):
            if default:
                s_.pop("pcs", None)
                log("자리 단추 PC 고르기", i + 1, s_["name"], "기본으로")
            else:
                s_["pcs"] = sorted(k for k, v in on.items() if v)
                log("자리 단추 PC 고르기", i + 1, s_["name"], len(s_["pcs"]), "대")
            spot_save()
            spot_paint()
            d.destroy()
        BB("모두 체크 (1번 빼고)", lambda: set_all(True))
        BB("모두 빼기", lambda: set_all(False))
        if msel["ids"]:
            BB("바둑판에서 고른 %d대" % len(msel["ids"]), lambda: ([on.__setitem__(a["id"], a["id"] in msel["ids"]) for a in ags], paint_()))
        BB("기본으로 되돌리기", lambda: save(True))
        pill_btn(bar_, "취소", d.destroy).pack(side="right", padx=3)
        pill_btn(bar_, "저장", save, col=MVC["acc"], fg="#fff", font=("맑은 고딕", 10, "bold"), padx=16).pack(side="right", padx=3)
        d.update_idletasks()
        d.geometry("+%d+%d" % (root.winfo_rootx() + 80, root.winfo_rooty() + 80))
        d.grab_set()

    spot_paint()

    # ── 메인 리스트: PC 마다 CPU·램·남은 용량·해상도·켜진 시간 ──
    from tkinter import ttk
    lsty = ttk.Style(root)
    lsty.configure("Lst.Treeview", font=("맑은 고딕", 11), rowheight=30)
    lsty.configure("Lst.Treeview.Heading", font=("맑은 고딕", 11, "bold"))
    # 12-22 2.24 사용자: '업데이트' 칸은 필요 없음(자동 업데이트가 함) · 옆으로 많이 나가 한눈에 안 보여 민원 → 창 폭에 맞춰 칸을 줄이고,
    # 사람이 칸 너비를 바꾸면 그 PC 에 기억해 다음부터 그대로 (moonview.json list_cols)
    LCOLS = (("no", "번호", 50), ("name", "설정이름", 300), ("addr_old", "기존 IP", 115), ("addr", "접속 IP", 115),
             ("cpu_nm", "CPU", 150), ("cpu", "CPU %", 90), ("gpu_nm", "그래픽카드", 170), ("gpu", "GPU %", 90), ("gmem", "그래픽 메모리", 140),
             ("mb_nm", "메인보드", 170),
             ("disk", "남은 용량", 100), ("ram", "램 사용량", 105),
             ("res", "해상도", 130), ("up", "켜진 시간", 115), ("ver", "버전", 75), ("state", "상태", 55))
    LMIN = {"name": 160, "mb_nm": 90, "cpu_nm": 90, "gpu_nm": 100}   # 창이 좁으면 이 칸들부터 줄인다 (글이 길어 잘려도 되는 칸)
    lcol_mine = {k: int(v) for k, v in (cfg.get("list_cols") or {}).items() if isinstance(v, (int, float)) and k in dict((c, 1) for c, _, _ in LCOLS)}
    ltv = ttk.Treeview(lst_fr, columns=[c for c, _, _ in LCOLS], show="headings", style="Lst.Treeview",
                       selectmode="browse")
    for c, t, w in LCOLS:
        ltv.heading(c, text=t)
        ltv.column(c, width=lcol_mine.get(c, w), anchor="w" if c == "name" else "center", stretch=False)   # 칸이 화면 끝까지 늘어나지 않게
    lcol_set = {c: lcol_mine.get(c, w) for c, _, w in LCOLS}   # 마지막으로 맞춘 너비 — 이와 다르면 사람이 끌어 바꾼 것

    def lcol_fit(e=None):
        """사람이 안 바꾼 칸을 글 길이에 맞추고, 창보다 넓으면 긴 글 칸부터 줄여 옆으로 안 나가게."""
        import tkinter.font as tkf
        avail = ltv.winfo_width() - 4
        if avail < 300:
            return
        fb, fn = tkf.Font(font=("맑은 고딕", 11, "bold")), tkf.Font(font=("맑은 고딕", 11))
        rows = [ltv.item(k, "values") for k in ltv.get_children()]
        want = {}
        for i, (c, t, w) in enumerate(LCOLS):
            if c in lcol_mine:
                want[c] = lcol_mine[c]
                continue
            n = max([fb.measure(t)] + [fn.measure(str(r[i])) for r in rows if i < len(r)]) + 14
            want[c] = min(n, 360 if c == "name" else 240)
        over = sum(want.values()) - avail
        for c in ("mb_nm", "gpu_nm", "cpu_nm", "name"):            # 설정이름은 가장 나중에 줄인다
            if over <= 0:
                break
            if c in lcol_mine:
                continue
            cut = min(over, max(0, want[c] - LMIN[c]))
            want[c] -= cut
            over -= cut
        free = [c for c, _, _ in LCOLS if c not in lcol_mine and c not in ("no", "state")]
        tot = sum(want[c] for c in free)
        if over > 0 and tot:                               # 그래도 넓으면(작은 화면) 나머지 칸을 같은 비율로 — 끝 글자가 조금 잘려도 옆으로는 안 나간다
            k = max(0.5, (tot - over) / tot)
            for c in free:
                want[c] = int(want[c] * k)
        for c, w in want.items():
            if lcol_set.get(c) != w:
                ltv.column(c, width=w)
                lcol_set[c] = w

    def lcol_saved(e=None):
        """칸 너비를 끌어 바꿨으면 기억한다."""
        ch = {c: int(ltv.column(c, "width")) for c, _, _ in LCOLS if int(ltv.column(c, "width")) != lcol_set.get(c)}
        if ch:
            lcol_mine.update(ch)
            lcol_set.update(ch)
            try:
                save_cfg_items({"list_cols": dict(lcol_mine)})
            except Exception:
                pass
            log("메인 리스트 칸 너비 기억", ch)

    lfit = {"w": 0, "n": -1}

    def lcol_refit(e=None):                                 # 창 폭이 바뀌거나 처음 줄이 찼을 때만 (5초마다 칸이 출렁이지 않게)
        w, n = ltv.winfo_width(), len(ltv.get_children())
        if (w, n) != (lfit["w"], lfit["n"]):
            lfit.update(w=w, n=n)
            lcol_fit()

    ltv.bind("<Configure>", lambda e: root.after(200, lcol_refit), add="+")
    lsb = ttk.Scrollbar(lst_fr, orient="vertical", command=ltv.yview)
    ltv.configure(yscrollcommand=lsb.set)
    lsb.pack(side="right", fill="y")
    ltv.pack(fill="both", expand=True)
    ltv.tag_configure("off", foreground="#999")
    ltv.tag_configure("need", background="#c8f7c5", foreground="#0a6b1f")   # 업데이트가 필요한 PC — 초록

    def uptime_txt(sec):
        dd, hh, mm = sec // 86400, sec % 86400 // 3600, sec % 3600 // 60
        return ("%d일 %d시간" % (dd, hh)) if dd else ("%d시간 %d분" % (hh, mm))

    def refresh_list():
        with lock:
            ags = sorted(st["agents"], key=lambda a: (a["no"] or 9999, a["name"]))
            stats = dict(st.get("stats") or {})
        keep = set()
        for a in ags:
            x = stats.get(a["id"]) or {}
            res = x.get("res")
            need = a["online"] and ver_tuple(a.get("ver")) < ver_tuple(AGENT_VER)   # 게임 PC 쪽 코드가 옛 것
            vals = ("%s번" % a["no"] if a["no"] else "", "  " + a["name"], a.get("addr_old", ""), a.get("addr", ""),
                    x.get("cpu_nm", ""), "%d%%" % x["cpu"] if "cpu" in x else "",
                    x.get("gpu_nm", ""), "%d%%" % x["g_use"] if "g_use" in x else "",
                    ("%.1f / %dGB (%d%%)" % (x["g_mem"], x["g_tot"], round(100 * x["g_mem"] / x["g_tot"])))   # 꽉 찬 PC 는 게임 창을 줄일 후보 (12-14)
                    if x.get("g_tot") and "g_mem" in x else "", x.get("mb_nm", ""),
                    "%d GB" % x["disk_gb"] if "disk_gb" in x else "",
                    "%d%% / %dGB" % (x["ram"], x.get("ram_gb", 0)) if "ram" in x else "",
                    ("%d * %d" % tuple(res) + (" (%d%%)" % x["scale"] if x.get("scale", 100) != 100 else "")) if res else "",
                    uptime_txt(int(x["up"])) if "up" in x else "",
                    ver_disp(a.get("ver", "")) if a.get("ver") else "", "접속" if a["online"] else "끊김")
            keep.add(a["id"])
            tags = ("need",) if need else (() if a["online"] else ("off",))
            if ltv.exists(a["id"]):
                ltv.item(a["id"], values=vals, tags=tags)
            else:
                ltv.insert("", "end", iid=a["id"], values=vals, tags=tags)
        for k in ltv.get_children():
            if k not in keep:
                ltv.delete(k)
        for i, a in enumerate(ags):                          # 순서도 번호대로
            ltv.move(a["id"], "", i)
        if not lfit.get("ok") and any(stats.get(a["id"]) for a in ags):   # 상태가 처음 들어오면 글 길이에 맞춰 한 번
            lfit["ok"] = True
            lfit["n"] = -1
        lcol_refit()

    def drop_pc(aid):
        """조종만 하는 PC(Manager 회사 PC 등)를 바둑판에서 뺀다 — 그 PC 는 화면 보내기를 끄고 다시 켜지지 않는다
        (작은 그림·상태를 계속 올려 보내던 데이터가 없어진다, 12-15 사용자 '댓수 하나라도 줄여야 트래픽이 덜 걸린다')."""
        from tkinter import messagebox
        with lock:
            a = next((x for x in st["agents"] if x["id"] == aid), None)
        if not a:
            return
        nm = ("%d번 " % a["no"] if a["no"] else "") + a["name"]
        if a.get("online") and ver_tuple(a.get("ver", "")) < ver_tuple("20261210.167"):   # 옛 수신은 '끄기'를 몰라 다시 붙는다
            messagebox.showinfo("바둑판에서 빼기", "'%s' 은(는) 아직 옛 버전(%s)이라 뺄 수 없습니다.\n"
                                "자동 업데이트로 1.67 이 된 뒤(30분 안) 다시 하세요." % (nm, a.get("ver") or "?"), parent=root)
            return
        if not messagebox.askyesno("바둑판에서 빼기", "'%s' 을(를) 바둑판에서 뺄까요?\n\n"
                                   "그 PC 는 화면 보내기를 끄고 다시 켜지지 않습니다 (조종하는 바둑판은 그대로 씁니다).\n"
                                   "다시 넣으려면 그 PC 에서 설치를 다시 하며 '이 PC 도 바둑판에 띄우기'를 켜세요." % nm, parent=root):
            return
        try:
            with slock:
                send_msg(st["sock"], T_RENAME, json.dumps({"drop": [aid]}).encode("utf-8"))
            log("바둑판에서 빼기", aid, nm)
            status.configure(text="'%s' 을(를) 바둑판에서 뺐습니다" % nm)
        except Exception as e:
            messagebox.showerror("바둑판에서 빼기", "보내지 못했습니다: %r" % e, parent=root)

    def rename_dialog(aid):
        """[번호·이름 바꾸기] — 바둑판 칸·메인 리스트에서 오른쪽 클릭 (메인 리스트는 번호·이름 칸 두 번 클릭도).
        이미 쓰는 번호면 두 PC 번호를 맞바꿀지 묻는다. 중계(서버 PC)가 기억하므로 게임 PC 를 다시 깔아도 그대로."""
        from tkinter import messagebox
        with lock:
            ags = list(st["agents"])
        a = next((x for x in ags if x["id"] == aid), None)
        if not a:
            return
        if not st["sock"]:
            messagebox.showinfo("번호·이름 바꾸기", "지금 서버에 연결돼 있지 않습니다 — 다시 붙은 뒤에 해 주세요.", parent=root)
            return
        F = ("맑은 고딕", 11)
        w = tk.Toplevel(root, bg="#ffffff")
        w.title("번호·이름 바꾸기")
        w.transient(root)
        w.resizable(False, False)
        fr = tk.Frame(w, bg="#ffffff")
        fr.pack(padx=22, pady=(18, 10))
        tk.Label(fr, text="바둑판 번호", bg="#ffffff", font=F).grid(row=0, column=0, sticky="w", pady=4)
        nv = tk.StringVar(value=str(a["no"] or ""))
        en = tk.Entry(fr, textvariable=nv, font=F, width=6, justify="center")
        en.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=4)
        tk.Label(fr, text="번 (작은 번호가 앞 칸)", bg="#ffffff", fg="#64748b", font=("맑은 고딕", 10)).grid(
            row=0, column=2, sticky="w", padx=(6, 0))
        tk.Label(fr, text="이름", bg="#ffffff", font=F).grid(row=1, column=0, sticky="w", pady=4)
        mv_ = tk.StringVar(value=a["name"])
        ee = tk.Entry(fr, textvariable=mv_, font=F, width=40)
        ee.grid(row=1, column=1, columnspan=2, sticky="w", padx=(10, 0), pady=4)
        if "orig_no" in a:
            tk.Label(fr, text="설치 때 정한 것: %s%s" % ("%d번 " % a["orig_no"] if a["orig_no"] else "", a["orig_name"]),
                     bg="#ffffff", fg="#64748b", font=("맑은 고딕", 10)).grid(row=2, column=0, columnspan=3, sticky="w", pady=(6, 0))
        info = tk.Label(w, text="", bg="#ffffff", fg="#b91c1c", font=("맑은 고딕", 10))
        info.pack(padx=22, anchor="w")

        def send(obj):
            try:
                with slock:
                    send_msg(st["sock"], T_RENAME, json.dumps(obj, ensure_ascii=False).encode("utf-8"))
                status.configure(text="번호·이름을 바꿨습니다")
                return True
            except Exception as e:
                info.configure(text="보내지 못했습니다: %r" % e)
                return False

        def save(e=None):
            t = nv.get().strip()
            if t and not t.isdigit():
                info.configure(text="번호는 숫자로만 넣어 주세요 (비우면 번호 없음)")
                return
            no, name = int(t or 0), mv_.get().strip()
            if not name:
                info.configure(text="이름을 넣어 주세요")
                return
            items = [{"id": aid, "no": no, "name": name}]
            others = [x for x in ags if no and x["no"] == no and x["id"] != aid]
            if others:                                     # 같은 번호는 두지 않는다 — 그 PC(들)에는 겹치지 않는 번호를 준다
                # 예전엔 [아니요]=둘 다 같은 번호로 둘 수 있었고, 이미 겹친 번호를 맞바꾸면 겹침이 옮겨 다니기만 해 정리가 안 됐다 (12-15 베타 '1 2 2 3 4')
                used = {x["no"] for x in ags if x["no"] and x["id"] != aid and x not in others} | {no}
                gives = []
                for x in others:
                    g_ = a["no"] if a["no"] and a["no"] not in used else next(i for i in range(1, 10000) if i not in used)
                    used.add(g_)
                    gives.append((x, g_))
                if not messagebox.askyesno("번호·이름 바꾸기", "%d번은 이미 %s 입니다.\n\n번호를 맞바꿀까요?\n(%s)" % (
                        no, ", ".join("'%s'" % x["name"] for x in others),
                        ", ".join("'%s' 는 %d번으로" % (x["name"], g_) for x, g_ in gives)), parent=w):
                    return
                items += [{"id": x["id"], "no": g_, "name": x["name"]} for x, g_ in gives]
            if send({"set": items}):
                w.destroy()

        def reset():
            if send({"reset": [aid]}):
                w.destroy()

        bar = tk.Frame(w, bg="#ffffff")
        bar.pack(fill="x", padx=22, pady=(8, 16))
        for txt, fn in (("취소", w.destroy), ("저장", save)):
            tk.Button(bar, text=txt, command=fn, font=("맑은 고딕", 10), relief="flat", bg="#e2e8f0", padx=16, pady=3,
                      cursor="hand2").pack(side="right", padx=(6, 0))
        if "orig_no" in a:
            tk.Button(bar, text="원래대로", command=reset, font=("맑은 고딕", 10), relief="flat", bg="#e2e8f0", padx=12,
                      pady=3, cursor="hand2").pack(side="left")
        w.bind("<Return>", save)
        w.bind("<Escape>", lambda e: w.destroy())
        w.update_idletasks()
        x = root.winfo_rootx() + max(0, (root.winfo_width() - w.winfo_width()) // 2)
        y = root.winfo_rooty() + max(0, (root.winfo_height() - w.winfo_height()) // 3)
        w.geometry("+%d+%d" % (x, y))
        try:
            w.grab_set()
        except Exception:
            pass
        en.focus_set()
        en.select_range(0, "end")

    def renumber_all():
        """[번호 정리] 지금 순서(번호 → 이름) 그대로 1번부터 겹침·빈칸 없이 다시 매긴다."""
        from tkinter import messagebox
        if not st["sock"]:
            messagebox.showinfo("번호 정리", "지금 서버에 연결돼 있지 않습니다 — 다시 붙은 뒤에 해 주세요.", parent=root)
            return
        with lock:
            ags = sorted(st["agents"], key=lambda a: (a["no"] == 0, a["no"], a["name"]))
        items = [{"id": a["id"], "no": i + 1, "name": a["name"], "_old": a["no"]} for i, a in enumerate(ags) if a["no"] != i + 1]
        if not items:
            messagebox.showinfo("번호 정리", "번호가 이미 1번부터 겹침 없이 정리돼 있습니다.", parent=root)
            return
        lines = ["%s : %s → %d번" % (x["name"][:24], ("%d번" % x["_old"]) if x["_old"] else "번호 없음", x["no"]) for x in items]
        if len(lines) > 15:
            lines = lines[:15] + ["… 외 %d대" % (len(lines) - 15)]
        if not messagebox.askyesno("번호 정리", "1번부터 겹침·빈칸 없이 다시 매깁니다 (지금 순서 그대로).\n\n" + "\n".join(lines) + "\n\n바꿀까요?", parent=root):
            return
        try:
            with slock:
                send_msg(st["sock"], T_RENAME, json.dumps({"set": [{k: v for k, v in x.items() if k != "_old"} for x in items]},
                                                          ensure_ascii=False).encode("utf-8"))
            status.configure(text="번호를 정리했습니다 (%d대)" % len(items))
            log("번호 정리", len(items))
        except Exception as e:
            messagebox.showinfo("번호 정리", "보내지 못했습니다: %r" % e, parent=root)

    def pc_menu(e, aid):
        """칸·줄 오른쪽 클릭 메뉴."""
        m = tk.Menu(root, tearoff=0, font=("맑은 고딕", 10))
        m.add_command(label="번호·이름 바꾸기…", command=lambda: rename_dialog(aid))
        m.add_command(label="번호 정리 (1번부터 겹침 없이)…", command=renumber_all)
        m.add_command(label="바둑판에서 빼기…", command=lambda: drop_pc(aid))
        try:
            m.tk_popup(e.x_root, e.y_root)
        finally:
            m.grab_release()

    def lst_click(e):
        row = ltv.identify_row(e.y)
        if row:
            select(row)
        lcol_saved()

    ltv.bind("<ButtonRelease-1>", lst_click)
    def lst_dbl(e):
        row, col = ltv.identify_row(e.y), ltv.identify_column(e.x)
        if not row:
            return
        if col in ("#1", "#2"):                            # 번호·설정이름 칸은 바꾸기 (12-14)
            rename_dialog(row)
        else:
            zoom_up(row)

    ltv.bind("<Double-Button-1>", lst_dbl)
    ltv.bind("<Button-3>", lambda e: ltv.identify_row(e.y) and (select(ltv.identify_row(e.y)), pc_menu(e, ltv.identify_row(e.y))))

    # ── 단축키: 바둑판 · 1:1 일반 창 · Moonlight 화면 어디서든 ──
    hot_held = set()

    def ordered():
        with lock:
            return [a for a in sorted(st["agents"], key=lambda a: (a["no"] or 9999, a["name"])) if a["online"]]

    def moon_front():
        """맨 앞 창이 바둑판이 띄운 Moonlight 면 (pid, 그 PC 번호이름)."""
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        p = wintypes.DWORD()
        u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(p))
        addr = next((a for a, pid in opened.items() if pid == p.value), None)
        with lock:
            ag = next((x for x in st["agents"] if addr and x.get("addr") == addr), None)
        return p.value, (ag or {}).get("id")

    def moon_hide(pid):
        moon_rect(MoonKeys.stream_window(pid))             # 옮겨 둔 자리 기억 — 다음 PC 도 거기에
        moon_away(pid)

    def moon_away(pid):
        """그 PC 의 Moonlight 를 끊지 않고 치운다. 화면 창은 최소화하지 않고 화면 밖에 둔다 —
        최소화하면 영상을 소화 못 해 '새 화면 기다림'이 쌓여 다시 꺼낼 때 한동안 멈춘 화면이 보이고
        (그때 누르면 엉뚱한 곳이 눌림), 화면 밖에 두면 계속 받아 그려서 꺼내는 순간 바로 살아 있다."""
        import ctypes
        u = ctypes.windll.user32
        sw = MoonKeys.stream_window(pid)
        for h, _ in MoonKeys.windows(pid):
            if h == sw and moon_park(h):
                continue
            if u.IsWindowVisible(h) and not u.IsIconic(h):
                MoonKeys.no_anim(h)
                u.ShowWindowAsync(h, 7)                    # 화면 밖에 둘 수 없으면 예전처럼 내려 둔다

    def moon_unmin(h):
        """최소화된 Moonlight 를 앞으로 빼앗지 않고, 맨 뒤 순서로 '지금 보던 창 자리'에 되살린다.
        (윈도우는 되살릴 때 화면 밖 자리를 화면 안으로 끌어오므로, 보던 창 바로 뒤에 깔아 안 보이게 한 다음 치운다.)
        최소화된 Moonlight 는 영상을 소화 못 해 1초에 서너 번 '화면 통째로 다시'를 요청하고,
        그 큰 화면이 같은 곳 회선을 흔들어 보고 있는 PC 화면까지 흐려졌다 멈췄다 한다 — 그래서 최소화로 두지 않는다."""
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32

        class WP(ctypes.Structure):
            _fields_ = [("length", wintypes.UINT), ("flags", wintypes.UINT), ("showCmd", wintypes.UINT),
                        ("ptMin", wintypes.POINT), ("ptMax", wintypes.POINT), ("rc", wintypes.RECT)]

        class MI(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                        ("dwFlags", wintypes.DWORD)]
        wp = WP()
        wp.length = ctypes.sizeof(WP)
        if not u.GetWindowPlacement(h, ctypes.byref(wp)):
            return False
        last = moon_geo.get("last")
        if last:                                           # 보던 창 자리 (작업 영역 기준이라 그만큼 뺀다)
            x, y, w, hh = last
            ox = oy = 0
            u.MonitorFromPoint.restype = ctypes.c_void_p
            m = u.MonitorFromPoint(wintypes.POINT(x + w // 2, y + hh // 2), 2)
            mi = MI()
            mi.cbSize = ctypes.sizeof(MI)
            if m and u.GetMonitorInfoW(ctypes.c_void_p(m), ctypes.byref(mi)):
                ox, oy = mi.rcWork.left - mi.rcMonitor.left, mi.rcWork.top - mi.rcMonitor.top
            wp.rc = wintypes.RECT(x - ox, y - oy, x - ox + w, y - oy + hh)
        MoonKeys.no_anim(h)
        u.SetWindowPos(h, 1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)   # 맨 뒤로 먼저
        wp.showCmd, wp.flags = 4, 0                        # SW_SHOWNOACTIVATE
        u.SetWindowPlacement(h, ctypes.byref(wp))
        u.SetWindowPos(h, 1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)
        return not u.IsIconic(h)

    park_fail = set()                                      # 화면 밖에 못 둔 창 — 다시 꺼냈다 내렸다 반복하면 깜박이므로 그만 시도

    def moon_park(h):
        """창을 같은 크기 그대로 지금 모니터 바로 아래(화면 밖)로. 됐으면 True."""
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32

        class MI(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                        ("dwFlags", wintypes.DWORD)]
        r = wintypes.RECT()
        if not h or not u.IsWindowVisible(h) or h in park_fail:
            return False
        if u.IsIconic(h):                                  # 최소화돼 있으면 꺼낸 다음 치운다 — 꺼내는 0.2초 동안 보던 자리에 펼쳐져
            ex0 = u.GetWindowLongW(h, -20)                 # 깜박였으므로 (12-11 실측) 그동안은 완전 투명으로 (화면 변화 0 · 영상 이상 없음 확인)
            u.SetWindowLongW(h, -20, ex0 | 0x80000)        # WS_EX_LAYERED
            u.SetLayeredWindowAttributes(h, 0, 0, 2)
            try:
                if not moon_unmin(h):
                    park_fail.add(h)
                    return False
                return moon_park(h)                        # 이제 최소화 아님 — 화면 밖으로
            finally:
                u.SetWindowLongW(h, -20, ex0)
        if not u.GetWindowRect(h, ctypes.byref(r)):
            return False
        u.MonitorFromRect.restype = ctypes.c_void_p
        def shape(r):                                      # 전체 화면이면 숨겨 둘 때 미리 테두리 떼고 보일 모니터 크기로 — 보이는 순간
            if not cfg.get("moon_full", True):             # 크기가 바뀌면 Moonlight 가 화면을 새로 만들며 한 번 더 깜박인다
                return r, 0x0001, 0
            lm = moon_geo.get("last")
            mr = mon_rect_at(lm[0] + lm[2] // 2, lm[1] + lm[3] // 2) if lm else None
            if not mr:
                return r, 0x0001, 0
            framed = 0x0020 if moon_borderless(h, True) else 0
            if framed or (r.right - r.left, r.bottom - r.top) != (mr[2], mr[3]):
                return wintypes.RECT(r.left, r.top, r.left + mr[2], r.top + mr[3]), 0, framed
            return r, 0x0001, framed

        if not u.MonitorFromRect(ctypes.byref(r), 0):      # 이미 어느 모니터에도 안 걸침 (화면 밖)
            r2, sz, framed = shape(r)
            if not sz or framed:                           # 제자리에서 모양만
                u.SetWindowPos(h, 1, 0, 0, r2.right - r2.left, r2.bottom - r2.top, 0x0002 | 0x0010 | sz | framed)
            return True
        m = u.MonitorFromRect(ctypes.byref(r), 2)
        mi = MI()
        mi.cbSize = ctypes.sizeof(MI)
        if not m or not u.GetMonitorInfoW(ctypes.c_void_p(m), ctypes.byref(mi)):
            return False
        r, sz, framed = shape(r)
        y = mi.rcMonitor.bottom + 60
        t = wintypes.RECT(r.left, y, r.right, y + r.bottom - r.top)
        if u.MonitorFromRect(ctypes.byref(t), 0):          # 그 아래에 다른 모니터가 있으면 (회사처럼 위아래 배치) — 모든 모니터보다 아래로
            y = u.GetSystemMetrics(77) + u.GetSystemMetrics(79) + 60   # 가상 화면 위 + 높이
            t = wintypes.RECT(r.left, y, r.right, y + r.bottom - r.top)
            if u.MonitorFromRect(ctypes.byref(t), 0):
                park_fail.add(h)
                log("고화질 창을 화면 밖에 못 둠 — 내려 둠")
                return False
        MoonKeys.no_anim(h)
        ok = bool(u.SetWindowPos(h, 1, r.left, y, r.right - r.left, r.bottom - r.top, sz | framed | 0x0010))   # 맨 뒤 · (크기) · 앞으로 안 뺏음
        if ok and u.GetForegroundWindow() == h:            # 화면 밖 창이 키보드를 계속 잡고 있지 않게 바둑판을 앞으로
            try:
                MoonKeys.force_front(int(root.wm_frame(), 16))
            except Exception:
                pass
        return ok

    def hot(acts, ctx, key=False):
        """단축키 하나 처리. ctx: board(바둑판) · big(1:1 일반 창) · moon(1:1 Moonlight 화면)."""
        order = ["open", "prev", "next", "first", "file"] if ctx == "board" else \
            ["close", "prev", "next", "first", "max", "zoom", "mouse", "minimize", "file", "cap"]
        act = next((a for a in order if a in acts), None)
        if not act:
            return
        mpid, cur = moon_front() if ctx == "moon" else (None, big["aid"] if ctx == "big" and big["win"] else sel[0])
        if act == "open":
            if ctx == "board":                             # 바둑판 위에 마우스가 있으면 ` = 바둑판 최소화 (급히 가릴 때 ` 두 번: 1:1 닫기 → 바둑판 내리기)
                try:
                    x, y = root.winfo_pointerxy()
                    rx, ry = root.winfo_rootx(), root.winfo_rooty()
                    if rx <= x < rx + root.winfo_width() and ry - 40 <= y < ry + root.winfo_height():
                        root.iconify()
                        mk.hidden = True
                        return
                except Exception:
                    pass
            if sel[0]:
                zoom(sel[0])
        elif act in ("prev", "next", "first"):
            ids = [a["id"] for a in ordered()]
            if not ids:
                return
            if act == "first":
                t = ids[0]
            else:
                warm["dir"] = 1 if act == "next" else -1   # 미리 연결은 이 방향으로
                cur0 = cur
                if cur not in ids:                         # 지금 보는 PC 를 못 찾으면 — 예전엔 1번으로 가 버렸다 (12-17 사용자 'F7 누르면 1번으로')
                    for c in (big.get("aid") if big["win"] else None, (tb.get("last") or (0, 0, None))[2],
                              (vid.get("show") or {}).get("aid"), sel[0]):
                        if c in ids:
                            cur = c
                            break
                if cur not in ids:
                    log("넘기기 — 지금 PC 를 몰라 그대로", act, ctx, cur0, big.get("aid"))
                    return
                i = ids.index(cur)
                t = ids[(i + (1 if act == "next" else -1)) % len(ids)]
                nm_ = {a["id"]: a["name"] for a in ordered()}
                log("넘기기", act, ctx, nm_.get(cur, cur), "→", nm_.get(t, t), "" if cur == cur0 else "(지금 PC 다시 찾음: %s)" % cur0)
            select(t)
            if ctx != "board":
                zoom(t)
                if big["win"]:                             # 일반 창으로 열렸으면 그 창을 맨 앞으로 (키가 바로 먹게)
                    big["win"].update_idletasks()
                    MoonKeys.force_front(int(big["win"].wm_frame(), 16))
                    big["lbl"].focus_force()
                if ctx == "moon" and mpid and opened.get(next((x.get("addr") for x in ordered() if x["id"] == t), "")) != mpid:
                    root.after(30, lambda: None if zw["wait"] else moon_hide(mpid))   # 새 화면이 앞에 뜬 다음 앞 화면을 내린다 (새 화면을 기다리는 중이면 그대로 두어 빈 화면이 안 보이게 — 새 화면이 뜰 때 치움)
        elif act == "close":
            if key:
                mk.close_t = time.time()
            if ctx == "big":
                big_close()
            elif mpid:
                moon_hide(mpid)
            root.after(80, lambda: (MoonKeys.force_front(int(root.wm_frame(), 16)), root.focus_force()))
        elif act == "max":
            if ctx == "big":
                w = big["win"]
                if cfg.get("moon_full", True) or big.get("full"):   # 모니터 전체 ↔ 보통
                    on = not big.get("full")
                    big_full(w, on)                        # 이번 창만 — 다음에 열 때는 언제나 모니터 전체
                else:
                    w.state("normal" if w.state() == "zoomed" else "zoomed")
            else:                                          # 고화질: 보통 창 최대화 ↔ 원래 크기 (Moonlight 전체 화면(Ctrl+Alt+Shift+X)은 마우스를 창 안에 가둬서 안 씀)
                import ctypes
                u = ctypes.windll.user32
                h = MoonKeys.stream_window(mpid) if mpid else None
                if h:
                    from ctypes import wintypes
                    MoonKeys.no_anim(h)
                    r = wintypes.RECT()
                    u.GetWindowRect(h, ctypes.byref(r))
                    full = not (u.GetWindowLongW(h, -16) & 0x00C00000)   # 지금 테두리 없는 전체 화면인지
                    cfg["moon_full"] = not full                    # 다음에 여는 PC 도 같은 방식으로
                    save_cfg_items({"moon_full": cfg["moon_full"]})
                    if not full:
                        moon_place(h, r.left, r.top, r.right - r.left, r.bottom - r.top)
                    else:                                          # 보통 창: 그 모니터 가운데 80% 크기
                        moon_borderless(h, False)
                        mr = mon_rect_at((r.left + r.right) // 2, (r.top + r.bottom) // 2) or (r.left, r.top, r.right - r.left, r.bottom - r.top)
                        w2, h2 = int(mr[2] * 0.8), int(mr[3] * 0.8)
                        u.SetWindowPos(h, 0, mr[0] + (mr[2] - w2) // 2, mr[1] + (mr[3] - h2) // 2, w2, h2, 0x0010 | 0x0020 | 0x0040)
                    try:
                        tbar_tab(h, True)                          # 전체 화면 표시도 같이 (보통 창이면 작업 표시줄이 다시 위로)
                        tbar["st"][h] = True
                    except Exception:
                        pass
                    moon_rect(h)
                    MoonKeys.force_front(h)
        elif act == "zoom" and ctx == "big" and big["ctl"]:
            toggle_crop()
        elif act == "mouse" and ctx == "moon":
            threading.Thread(target=MoonKeys.send, args=(0x5A,), daemon=True).start()       # Ctrl+Alt+Shift+Z
        elif act == "cap":                                 # 📷 지금 보는 1:1 화면을 그림 파일로 (12-14)
            h = MoonKeys.stream_window(mpid) if ctx == "moon" and mpid else (big.get("hwnd") if ctx == "big" and big["win"] else None)
            ag = next((x for x in st["agents"] if x["id"] == cur), None) or {}
            if h:
                def th(h=h, ag=ag):
                    path, why = capture_hwnd(h, ag.get("no"), ag.get("name") or cur or "", cap_dir(cfg))
                    log("캡처", path or why)
                    root.after(0, lambda: tb_flash("✓ 캡처 저장됨 — %s" % os.path.dirname(path) if path else "캡처 실패: " + why))
                threading.Thread(target=th, daemon=True).start()
        elif act == "file":                                # ⇆ 파일 주고받기 — 지금 보는(고른) PC 와
            if cur:
                file_window(cur)
        elif act == "minimize":
            if ctx == "big":
                big["win"].iconify()
            elif mpid:
                moon_hide(mpid)

    def board_key(e, down):
        vk = e.keycode
        if not down:
            hot_held.discard(vk)
            return
        if cfg.get("hotkeys_off") or vk in hot_held or vk in MOD_KEYS:
            return
        acts = hk_find(hk, vk, cur_mods())
        if acts:
            hot_held.add(vk)
            hot(acts, "board")
            return "break"

    # ── 1:1 창 위 단추 띠 (리모트티처럼 · 유리 느낌 둥근 띠 + 말풍선 설명) ──
    # 띠는 그림 한 장(그림자·둥근 모서리까지)을 윈도우가 그대로 겹쳐 그리게 한다 (UpdateLayeredWindow).
    TB_BTNS = (("cap", "화면 캡처 (저장 폴더는 환경 설정 → 캡처)"),   # 돋보기 자리에 캡처 (12-14 사용자)
               ("file", "파일 주고받기 (이 PC ↔ 그 PC)"),
               ("max", "최대화 ↔ 원래 크기"), ("close", "1:1 창 닫기"),
               ("hide", "메뉴 숨기기"), None, ("first", "처음 PC 로"), ("prev", "이전 PC 로"), ("next", "다음 PC 로"))
    TB_MINI = (("show", "메뉴 보이기"), ("max", "최대화 ↔ 원래 크기"))   # 메뉴를 숨겼을 때 남는 작은 띠
    TB_TINT = {"file": ((253, 186, 116), (234, 88, 12)), "close": ((255, 128, 128), (239, 68, 68)), "prev": ((125, 185, 255), (37, 99, 235)),
               "next": ((110, 231, 160), (22, 163, 74)), "first": ((125, 185, 255), (37, 99, 235))}
    tb = {"win": None, "tip": None, "t": 0.0, "ctx": None, "shown": None, "name": "", "no": 0,
          "hover": None, "down": None, "hits": [], "cache": {}, "tipc": {}, "tipkey": None, "alpha": 255,
          "mini": bool(cfg.get("tb_mini")),
          "pos": None, "drag": None, "last": None, "base": None,
          "rel": tuple(cfg["tb_rel"]) if cfg.get("tb_rel") else None}   # 띠 자리 = 창 위 가운데 기준 (가로, 세로) 차이 — 창이 어느 모니터에 있든 따라간다

    def tb_font(sz, bold=True):
        from PIL import ImageFont
        for f in (("malgunbd.ttf" if bold else "malgun.ttf"), "malgun.ttf", "segoeuib.ttf", "arial.ttf"):
            try:
                return ImageFont.truetype(f, sz)
            except Exception:
                pass
        return ImageFont.load_default()

    def tb_num_font(sz):
        from PIL import ImageFont
        for f in ("seguibl.ttf", "segoeuib.ttf", "malgunbd.ttf", "arialbd.ttf"):   # 숫자는 아주 굵은 글꼴
            try:
                return ImageFont.truetype(f, sz)
            except Exception:
                pass
        return tb_font(sz)

    def name_osd(target, no, nm, cl, cr_, top):
        """1:1 을 열거나 다른 PC 로 넘기면 창 왼쪽 위에 'N번 이름'을 3초 띄웠다가 흐려지며 사라진다 (12-15 사용자 요청, 리모트티처럼).
        떠 있는 동안 1:1 창을 줄이거나 키우면 글씨 크기·자리도 따라간다 (osd_follow)."""
        import ctypes
        if not nm:
            return
        if not tb.get("osd"):
            w = tb_window()
            h = w._tb_hwnd
            u_ = __import__("ctypes").windll.user32
            u_.SetWindowLongW(h, -20, u_.GetWindowLongW(h, -20) | 0x20)   # 마우스는 그대로 아래 1:1 창으로 (TRANSPARENT)
            tb["osd"] = w
        tok = tb["osd_tok"] = tb.get("osd_tok", 0) + 1
        tb["osd_st"] = {"tok": tok, "text": ("%d번  %s" % (no, nm)) if no else nm, "alpha": 255, "geo": None}
        osd_follow(target, cl, cr_, top, force=True)
        try:
            u_ = __import__("ctypes").windll.user32
            u_.GetWindow.restype = ctypes.c_void_p
            w = tb["osd"]
            after = -1 if u_.GetWindowLongW(ctypes.c_void_p(target), -20) & 0x8 else (u_.GetWindow(ctypes.c_void_p(target), 3) or -2)
            if after == w._tb_hwnd:
                after = None
            if after:
                u_.SetWindowPos(ctypes.c_void_p(w._tb_hwnd), ctypes.c_void_p(after), 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x200)
        except Exception:
            pass

        def fade(n=0):
            st_ = tb.get("osd_st")
            if not st_ or st_["tok"] != tok:
                return
            if n >= 8:
                tb["osd_st"] = None
                tb_off(tb["osd"])
                return
            st_["alpha"] = int(255 * (1 - n / 8))
            g_ = st_["geo"]
            if g_:
                tb_layer(tb["osd"], st_["im"], g_[0], g_[1], st_["alpha"])
            root.after(40, lambda: fade(n + 1))
        root.after(3000, fade)                             # 3초 (12-15 사용자, 처음엔 5초)

    def osd_follow(target, cl, cr_, top, force=False):
        """이름 글씨를 지금 1:1 창 크기·자리에 맞춰 다시 그린다 (바뀌었을 때만)."""
        from PIL import Image, ImageDraw
        st_ = tb.get("osd_st")
        if not st_ or not tb.get("osd"):
            return
        cw = max(300, cr_ - cl)
        key = (cl, cr_, top, int(tb.get("size", (0, 40))[1]))
        if not force and st_.get("key") == key:
            return
        st_["key"] = key
        sz = max(14, int(cw * 0.01365))                    # 창 너비에 비례 (12-15 사용자 '1/2 로' 다음 '30% 더 키워')
        f = tb_font(sz)
        text = st_["text"]
        tw = ImageDraw.Draw(Image.new("L", (1, 1))).textlength(text, font=f)
        pad = int(sz * 0.35)
        im = Image.new("RGBA", (int(tw) + pad * 2, int(sz * 1.45)), (0, 0, 0, 215))
        ImageDraw.Draw(im).text((pad, im.size[1] / 2), text, font=f, fill=(255, 255, 255, 255), anchor="lm")
        x = cl + int(cw * 0.03)
        y = top + (key[3] + 4) // 2                        # 맨 위와 띠 아래의 중간 (12-15 사용자 '살짝 밑으로, 중간 정도')
        st_["im"], st_["geo"] = im, (x, y)
        tb_layer(tb["osd"], im, x, y, st_["alpha"])

    def name_osd_off():
        if tb.get("osd"):
            tb["osd_tok"] = tb.get("osd_tok", 0) + 1
            tb_off(tb["osd"])
        tb["osd_st"] = None

    def tb_yoff():
        """띠 그림 위쪽의 투명한 그림자 여백(M=12) — 그만큼 위로 올려 띠가 창 맨 위에 딱 붙게 (12-13 사용자 '여백 남기지 말고')."""
        return int(12 * tb_scale() * float(cfg.get("tb_size", 0.62)))

    def tb_scale():
        try:
            return max(1.0, root.winfo_fpixels("1i") / 96.0)
        except Exception:
            return 1.0

    def tb_icon(dr, act, x, y, k, col):
        """단추 그림 (32칸 기준 좌표를 k 배로)."""
        P = lambda px, py: (x + px * k, y + py * k)
        wd = lambda v: max(1, int(round(v * k)))
        if act == "cap":                                   # 사진기
            dr.rounded_rectangle([P(5.5, 10.5), P(26.5, 25)], radius=3 * k, outline=col, width=wd(2.4))
            dr.polygon([P(11, 10.5), P(13, 7), P(19, 7), P(21, 10.5)], fill=col)
            dr.ellipse([P(11.5, 13.2), P(20.5, 22.2)], outline=col, width=wd(2.4))
            dr.ellipse([P(22, 12.6), P(24.2, 14.8)], fill=col)
        if act == "zoom":
            dr.ellipse([P(7.5, 7.5), P(19.5, 19.5)], outline=col, width=wd(2.6))
            dr.line([P(18, 18), P(24.5, 24.5)], fill=col, width=wd(3.6))
            dr.ellipse([P(22.7, 22.7), P(26.3, 26.3)], fill=col)
        elif act == "max":
            for cx, cy, sx, sy in ((8, 8, 1, 1), (24, 8, -1, 1), (8, 24, 1, -1), (24, 24, -1, -1)):
                dr.line([P(cx, cy + 6 * sy), P(cx, cy), P(cx + 6 * sx, cy)], fill=col, width=wd(2.6), joint="curve")
                dr.line([P(cx, cy), P(cx + 4.5 * sx, cy + 4.5 * sy)], fill=col, width=wd(2.2))
        elif act == "file":                                # ⇆ 위는 오른쪽, 아래는 왼쪽
            for yy, s_ in ((11.5, 1), (20.5, -1)):
                xa, xb = (8, 24) if s_ == 1 else (24, 8)
                dr.line([P(xa, yy), P(xb, yy)], fill=col, width=wd(2.8))
                dr.line([P(xb - 4.5 * s_, yy - 4.5), P(xb, yy), P(xb - 4.5 * s_, yy + 4.5)], fill=col, width=wd(2.8),
                        joint="curve")
        elif act in ("hide", "show"):                      # 겹 꺾쇠 (위로 접기 / 아래로 펴기)
            for oy in (0, 6):
                yy = (lambda v: v + oy) if act == "hide" else (lambda v: 32 - v - oy)
                pts = [P(10, yy(16)), P(16, yy(10)), P(22, yy(16))]
                dr.line(pts, fill=col, width=wd(2.8), joint="curve")
                for px, py in pts[::2]:
                    r = 1.4 * k
                    dr.ellipse([px - r, py - r, px + r, py + r], fill=col)
        elif act == "close":
            dr.line([P(10, 10), P(22, 22)], fill=col, width=wd(3.2))
            dr.line([P(22, 10), P(10, 22)], fill=col, width=wd(3.2))
        elif act == "first":
            dr.rounded_rectangle([P(8.5, 9), P(11.5, 23)], radius=1.2 * k, fill=col)
            dr.polygon([P(24, 9), P(24, 23), P(13.5, 16)], fill=col)
        elif act in ("prev", "next"):
            s = 1 if act == "next" else -1
            X = lambda v: 16 + (v - 16) * s
            dr.line([P(X(8.5), 16), P(X(22), 16)], fill=col, width=wd(3.2))
            dr.line([P(X(16.5), 9.5), P(X(23), 16), P(X(16.5), 22.5)], fill=col, width=wd(3.2), joint="curve")
            for px, py in ((X(8.5), 16), (X(23), 16), (X(16.5), 9.5), (X(16.5), 22.5)):
                r = 1.6 * k
                dr.ellipse([px * k + x - r, py * k + y - r, px * k + x + r, py * k + y + r], fill=col)

    def tb_render(no, name, hover, down):
        """띠 그림 한 장과 단추 자리들을 만든다 (같은 상태면 저장해 둔 것)."""
        mini = tb["mini"]
        btns = TB_MINI if mini else TB_BTNS
        if mini:
            no, name = 0, ""
        key = (no, name, hover, down, mini)
        if key in tb["cache"]:
            return tb["cache"][key]
        from PIL import Image, ImageDraw, ImageFilter
        d, SS = tb_scale() * float(cfg.get("tb_size", 0.62)), 3   # 리모트티처럼 작게 (1 = 예전 크기)
        k = d * SS
        M, PAD, BS, GAP, SEP = 12, 6, 34, 3, 13             # 그림자 여백 · 안쪽 여백 · 단추 · 사이 · 칸막이
        fnt_no, fnt = tb_num_font(int(20 * k)), tb_font(int(12 * k))   # 번호는 크고 굵게 (12-15 사용자 '숫자가 너무 작다', 예전 11)
        meas = ImageDraw.Draw(Image.new("L", (1, 1)))
        label = ""                                         # 이름 글씨는 안 쓴다 — 띠 크기가 PC 마다 같아야 단추 자리가 안 바뀐다
        tw = 0
        badge = ("%d" % no) if no else ""
        bw = max(34, meas.textlength(max(badge, "88", key=len), font=fnt_no) / k + 14) if badge else 0
        name_w = 0 if mini else (bw + 7 if bw else 0) + tw + 14
        btn_w = sum(SEP if b is None else BS + GAP for b in btns) - GAP
        W, H = M * 2 + PAD + (2 if mini else 8) + name_w + btn_w + PAD + (2 if mini else 4), M * 2 + PAD * 2 + BS
        im = Image.new("RGBA", (int(W * k), int(H * k)), (0, 0, 0, 0))
        # 그림자
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([M * k, (M + 2.5) * k, (W - M) * k, (H - M + 2.5) * k],
                                             radius=(H / 2 - M) * k, fill=(0, 0, 0, 150))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6 * k)))
        # 띠 바탕: 위가 조금 밝은 어두운 유리
        x0, y0, x1, y1 = M * k, M * k, (W - M) * k, (H - M) * k
        rad = (H / 2 - M) * k
        grad = Image.new("RGBA", im.size)
        gd = ImageDraw.Draw(grad)
        for yy in range(int(y0), int(y1) + 1):
            t = (yy - y0) / max(1, y1 - y0)
            gd.line([(x0, yy), (x1, yy)], fill=(int(58 - 26 * t), int(63 - 28 * t), int(76 - 31 * t), 242))
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=255)
        im.paste(grad, (0, 0), mask)
        dr = ImageDraw.Draw(im)
        ov = Image.new("RGBA", im.size, (0, 0, 0, 0))     # 반투명 선·반짝임은 따로 그려 겹친다 (바로 그리면 구멍이 남)
        do = ImageDraw.Draw(ov)
        do.rounded_rectangle([x0, y0, x1, y1], radius=rad, outline=(255, 255, 255, 46), width=max(1, int(k)))
        do.rounded_rectangle([x0 + 3 * k, y0 + 1.5 * k, x1 - 3 * k, y0 + (H / 2 - M) * k], radius=rad,
                             fill=(255, 255, 255, 12))    # 위쪽 반짝임
        # PC 번호 · 이름
        cx = M + PAD + (2 if mini else 8)
        cy = H / 2
        if badge:
            bx0, by0, bx1, by1 = cx * k, (cy - 15) * k, (cx + bw) * k, (cy + 15) * k
            bg = Image.new("RGBA", im.size)
            bgd = ImageDraw.Draw(bg)
            for xx in range(int(bx0), int(bx1) + 1):
                t = (xx - bx0) / max(1, bx1 - bx0)
                bgd.line([(xx, by0), (xx, by1)], fill=(int(124 - 65 * t), int(92 + 38 * t), int(250 - 4 * t), 255))
            bm = Image.new("L", im.size, 0)
            ImageDraw.Draw(bm).rounded_rectangle([bx0, by0, bx1, by1], radius=15 * k, fill=255)
            im.paste(bg, (0, 0), bm)
            dr.text(((bx0 + bx1) / 2, (by0 + by1) / 2), badge, font=fnt_no, fill=(255, 255, 255, 255), anchor="mm",
                    stroke_width=max(1, int(0.6 * k)), stroke_fill=(40, 20, 90, 255))   # 테두리로 숫자만 또렷하게
            cx += bw + 7
        if label:
            dr.text((cx * k, cy * k), label, font=fnt, fill=(241, 245, 249, 255), anchor="lm")
        if not mini:
            cx += tw + 14
            do.line([((cx - 7) * k, (cy - 11) * k), ((cx - 7) * k, (cy + 11) * k)], fill=(255, 255, 255, 34),
                    width=max(1, int(k)))
        # 단추들
        hits = []
        by = M + PAD
        for b in btns:
            if b is None:
                do.line([((cx + SEP / 2 - GAP / 2) * k, (cy - 11) * k), ((cx + SEP / 2 - GAP / 2) * k, (cy + 11) * k)],
                        fill=(255, 255, 255, 34), width=max(1, int(k)))
                cx += SEP
                continue
            act = b[0]
            light, deep = TB_TINT.get(act, ((232, 236, 243), (71, 85, 105)))
            col = light + (255,)
            off = 0.8 if down == act else 0
            if hover == act:
                hb = Image.new("RGBA", im.size)
                hd = ImageDraw.Draw(hb)
                for yy in range(int(by * k), int((by + BS) * k) + 1):
                    t = (yy - by * k) / (BS * k)
                    c2 = tuple(int(v * (1.18 - 0.3 * t)) if v * (1.18 - 0.3 * t) < 255 else 255 for v in deep)
                    hd.line([(cx * k, yy), ((cx + BS) * k, yy)], fill=c2 + (255 if down != act else 215,))
                hm = Image.new("L", im.size, 0)
                ImageDraw.Draw(hm).rounded_rectangle([cx * k, (by + off) * k, (cx + BS) * k, (by + BS + off) * k],
                                                     radius=10 * k, fill=255)
                im.paste(hb, (0, 0), hm)
                do.rounded_rectangle([cx * k, (by + off) * k, (cx + BS) * k, (by + BS + off) * k], radius=10 * k,
                                     outline=(255, 255, 255, 70), width=max(1, int(k)))
                col = (255, 255, 255, 255)
            tb_icon(dr, act, (cx + 1) * k, (by + 1 + off) * k, k, col)
            hits.append((act, b[1], int(cx * d), int(by * d), int((cx + BS) * d), int((by + BS) * d)))
            cx += BS + GAP
        im.alpha_composite(ov)
        out = im.resize((int(W * d), int(H * d)), Image.LANCZOS)
        if len(tb["cache"]) > 200:
            tb["cache"].clear()
        tb["cache"][key] = (out, hits)
        if hover is None and down is None:                 # 마우스를 올릴 때마다 그 자리에서 그리면 바쁜 집 PC 에선 한참 걸렸다 (12-13 '상단바 반응 느림')
            todo = [(no, name, a, dn, mini) for b in btns if b for a in (b[0],) for dn in (None, b[0])]
            def pre(i=0):
                if i < len(todo) and todo[i] not in tb["cache"]:
                    tb_render(*todo[i][:4])
                if i + 1 < len(todo):
                    root.after(15, lambda: pre(i + 1))
            root.after(30, pre)
        return out, hits

    def tb_tip_render(text, keyname):
        from PIL import Image, ImageDraw, ImageFilter
        d, SS = tb_scale(), 3
        k = d * SS
        fnt, fk = tb_font(int(12 * k)), tb_font(int(10.5 * k))
        meas = ImageDraw.Draw(Image.new("L", (1, 1)))
        tw = meas.textlength(text, font=fnt) / k
        kw = meas.textlength(keyname, font=fk) / k + 14 if keyname else 0
        M, AR = 10, 7                                      # 그림자 여백 · 꼭지 높이
        W, H = M * 2 + 14 + tw + (kw + 9 if kw else 0) + 14, M * 2 + AR + 32
        im = Image.new("RGBA", (int(W * k), int(H * k)), (0, 0, 0, 0))
        x0, y0, x1, y1 = M * k, (M + AR) * k, (W - M) * k, (H - M) * k
        ax = W / 2 * k
        shape = lambda dd, f: (dd.rounded_rectangle([x0, y0, x1, y1], radius=10 * k, fill=f),
                               dd.polygon([(ax - AR * k, y0 + 1), (ax, M * k), (ax + AR * k, y0 + 1)], fill=f))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        shape(ImageDraw.Draw(sh), (0, 0, 0, 120))
        sh = sh.filter(ImageFilter.GaussianBlur(4 * k))
        im.alpha_composite(sh, (0, int(2 * k)))
        dr = ImageDraw.Draw(im)
        shape(dr, (252, 252, 254, 255))
        cy = (y0 + y1) / 2
        dr.text((x0 + 14 * k, cy), text, font=fnt, fill=(30, 41, 59, 255), anchor="lm")
        if keyname:                                        # 키 모양 작은 상자
            kx0 = x0 + (14 + tw + 9) * k
            dr.rounded_rectangle([kx0, cy - 10 * k, kx0 + kw * k, cy + 10 * k], radius=5 * k,
                                 fill=(241, 245, 249, 255), outline=(203, 213, 225, 255), width=max(1, int(k)))
            dr.line([(kx0 + 4 * k, cy + 9.5 * k), (kx0 + (kw - 4) * k, cy + 9.5 * k)], fill=(203, 213, 225, 255),
                    width=max(1, int(1.5 * k)))
            dr.text((kx0 + kw / 2 * k, cy - 0.5 * k), keyname, font=fk, fill=(51, 65, 85, 255), anchor="mm")
        return im.resize((int(W * d), int(H * d)), Image.LANCZOS)

    def tb_layer(w, im, x, y, alpha=255):
        """그림 한 장(반투명·그림자 포함)을 그 창 모양 그대로 화면에 올린다."""
        import ctypes
        from ctypes import wintypes
        from PIL import Image, ImageChops
        u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
        vp = ctypes.c_void_p

        class BIH(ctypes.Structure):
            _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                        ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", ctypes.c_long),
                        ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]

        class BF(ctypes.Structure):
            _fields_ = [("op", ctypes.c_ubyte), ("flags", ctypes.c_ubyte), ("alpha", ctypes.c_ubyte), ("fmt", ctypes.c_ubyte)]
        u.GetDC.restype, u.GetDC.argtypes = vp, [vp]
        u.ReleaseDC.argtypes = [vp, vp]
        u.UpdateLayeredWindow.argtypes = [vp, vp, vp, vp, vp, vp, wintypes.DWORD, vp, wintypes.DWORD]
        g.CreateCompatibleDC.restype, g.CreateCompatibleDC.argtypes = vp, [vp]
        g.CreateDIBSection.restype, g.CreateDIBSection.argtypes = vp, [vp, vp, wintypes.UINT, vp, vp, wintypes.DWORD]
        g.SelectObject.restype, g.SelectObject.argtypes = vp, [vp, vp]
        g.DeleteObject.argtypes = [vp]
        g.DeleteDC.argtypes = [vp]
        W, H = im.size
        r, gg, b, a = im.split()                           # 윈도우는 '미리 곱한' 색을 받는다
        data = Image.merge("RGBA", (ImageChops.multiply(b, a), ImageChops.multiply(gg, a),
                                    ImageChops.multiply(r, a), a)).tobytes()
        hwnd = w._tb_hwnd
        w.geometry("%dx%d+%d+%d" % (W, H, x, y))
        sdc = u.GetDC(None)
        mdc = g.CreateCompatibleDC(sdc)
        bits = vp()
        bmp = g.CreateDIBSection(mdc, ctypes.byref(BIH(40, W, -H, 1, 32, 0, 0, 0, 0, 0, 0)), 0, ctypes.byref(bits), None, 0)
        old = g.SelectObject(mdc, bmp)
        try:
            ctypes.memmove(bits, data, len(data))
            pt, sz, src = wintypes.POINT(x, y), wintypes.SIZE(W, H), wintypes.POINT(0, 0)
            u.UpdateLayeredWindow(vp(hwnd), sdc, ctypes.byref(pt), ctypes.byref(sz), mdc, ctypes.byref(src), 0,
                                  ctypes.byref(BF(0, 0, alpha, 1)), 2)
        finally:
            g.SelectObject(mdc, old)
            g.DeleteObject(bmp)
            g.DeleteDC(mdc)
            u.ReleaseDC(None, sdc)

    def tb_window():
        import ctypes
        w = tk.Toplevel(root, bg="#000")
        w.overrideredirect(True)                           # 맨 위 고정 안 함 — 1:1 창 바로 위에만 둔다 (tb_z, 12-14)
        w.geometry("1x1+-3000+-3000")
        w.update_idletasks()
        u = ctypes.windll.user32
        h = u.GetParent(w.winfo_id()) or w.winfo_id()
        u.SetWindowLongW(h, -20, u.GetWindowLongW(h, -20) | 0x00080000 | 0x08000000 | 0x80)   # LAYERED·NOACTIVATE·TOOL
        w._tb_hwnd = h                                     # 숨기기·보이기는 투명 그림으로만 (창을 내렸다 올리면 그림이 안 올라감)
        return w

    def tb_off(w):
        from PIL import Image
        tb_layer(w, Image.new("RGBA", (1, 1), (0, 0, 0, 0)), -3000, -3000)

    def tb_draw(alpha=None):
        if not tb["shown"]:
            return
        if alpha is not None:
            tb["alpha"] = alpha
        im, hits = tb_render(tb["no"], tb["name"], tb["hover"], tb["down"])
        tb["hits"], tb["size"] = hits, im.size
        tb_layer(tb["win"], im, tb["shown"][0], tb["shown"][1], tb["alpha"])

    def tb_hit(e):
        return next((h for h in tb["hits"] if h[2] <= e.x < h[4] and h[3] <= e.y < h[5]), None)

    def tb_tip(hit):
        key = hit and hit[0]
        if key == tb["tipkey"]:
            return
        tb["tipkey"] = key
        if not hit or not tb["shown"]:                     # 띠가 막 숨은 뒤에 온 마우스 움직임
            tb["tipkey"] = None
            tb_off(tb["tip"])
            return
        k = (hk.get(hit[0]) or {})
        kn = k["k"][2] if k.get("k") and k.get("use", True) and not cfg.get("hotkeys_off") else ""
        tk_ = (hit[1], kn, tb_scale())
        im = tb["tipc"].get(tk_)
        if im is None:
            im = tb["tipc"][tk_] = tb_tip_render(hit[1], kn)
        bx = tb["shown"][0] + (hit[2] + hit[4]) // 2 - im.size[0] // 2
        by = tb["shown"][1] + hit[5] + int(2 * tb_scale())
        tb_layer(tb["tip"], im, bx, by)
        tb["tip"].attributes("-topmost", True)

    def tb_flash(text):
        """캡처 같은 단추를 누른 뒤 띠 아래에 2초 동안 짧은 알림."""
        if not tb["shown"]:
            return
        im = tb_tip_render(text, "")
        tb["tipkey"] = "_flash"
        tb_layer(tb["tip"], im, tb["shown"][0], tb["shown"][1] + tb.get("size", (0, 40))[1])
        tb["tip"].attributes("-topmost", True)
        root.after(2000, lambda: tb["tipkey"] == "_flash" and (tb.update(tipkey=None), tb_off(tb["tip"])))

    def tb_motion(e):
        if tb["drag"]:                                     # 빈 곳을 잡고 끄는 중 — 띠만 따라 옮긴다
            sx, sy, (px, py) = tb["drag"]
            tb["pos"] = (px + e.x_root - sx, py)           # 좌우로만 (창 안 맨 위에 붙어 있게 — 12-12 사용자 요청)
            if tb["shown"] and tb.get("size"):
                tb["shown"] = (tb["pos"][0] - tb["size"][0] // 2, tb["pos"][1] - tb_yoff())
                tb_draw()
            return
        h = tb_hit(e)
        act = h and h[0]
        if act != tb["hover"]:
            tb["hover"] = act
            if tb["down"] and tb["down"] != act:
                tb["down"] = None
            tb_draw()
            tb["win"].configure(cursor="hand2" if act else "fleur")
        tb_tip(h)

    def tb_leave(e):
        if tb["drag"]:
            return
        tb["hover"] = tb["down"] = None
        tb_draw()
        tb_tip(None)

    def tb_down(e):
        h = tb_hit(e)
        tb["down"], tb["down_t"] = h and h[0], time.time()
        if not h and tb["pos"]:                            # 빈 곳 — 옮기기 시작
            tb["drag"] = (e.x_root, e.y_root, tb["pos"])
            tb_tip(None)
            return
        tb_draw()
        if h:
            tb_fire(h[0])
            tb["down"] = None                              # 눌렀다는 표시는 남기지 않는다 — 누른 채 있는 동안 띠가 창을 못 따라가던 원인

    def tb_soon():
        """창 크기·자리가 바뀌는 일 뒤에 띠를 몇 번 더 맞춘다 — 창이 다 커지기 전에 한 번만 재서 옛 자리에 남던 것 (12-14)."""
        for ms in (30, 120, 300, 700, 1500):
            root.after(ms, lambda: (tb.update(t=0.0), tb_tick()))

    def tb_up(e):
        if tb["drag"]:
            tb["drag"] = None
            if tb.get("base"):                             # 창 기준 차이로 저장 — 다음엔 창이 다른 모니터에 있어도 그 창 위 같은 자리
                tb["rel"] = (int(tb["pos"][0] - tb["base"][0]), 0)
                save_cfg_items({"tb_rel": list(tb["rel"])})
            return
        tb["down"] = None
        tb_draw()

    def tb_fire(act):
        """단추를 누르는 순간 바로 — 예전엔 손을 뗄 때 같은 단추 위여야만 먹어서, 누르는 사이 살짝 움직이면 반응이 없었다 (12-14 사용자 '반응 없을 때가 있다')."""
        log("단추 띠 누름", act)
        tb_soon()
        if act in ("hide", "show"):   # 메뉴 숨기기 / 보이기 — 다음에 켤 때도 그대로
            tb["mini"] = act == "hide"
            save_cfg_items({"tb_mini": tb["mini"]})
            tb_tip(None)
            tb["hover"], tb["shown"], tb["t"] = None, None, 0.0
            tb_tick()
        elif tb["ctx"]:
            tb_tip(None)
            tgt = (tb.get("last") or (0,))[0]
            if tb["ctx"] == "moon" and tgt and ctypes_fg() != tgt:   # 앞 창이 아닌 고화질 위 띠를 눌렀으면 그 창부터 앞으로 (단추가 엉뚱한 창에 안 가게)
                MoonKeys.force_front(tgt)
                root.after(60, lambda a=act: hot([a], "moon"))
                return
            hot([act], tb["ctx"])

    def tb_make():
        tb["win"], tb["tip"] = tb_window(), tb_window()
        for ev, fn in (("<Motion>", tb_motion), ("<Leave>", tb_leave), ("<ButtonPress-1>", tb_down),
                       ("<ButtonRelease-1>", tb_up)):
            tb["win"].bind(ev, fn)

    def ctypes_fg():
        import ctypes
        return ctypes.windll.user32.GetForegroundWindow()

    def tb_hide():
        if tb["shown"]:
            tb_off(tb["win"])
            tb_off(tb["tip"])
            tb["shown"], tb["tipkey"], tb["hover"], tb["down"] = None, None, None, None
            name_osd_off()
        tb["ctx"] = None

    def tb_fade(n=0):
        if tb["shown"] and n <= 6:
            tb_draw(int(255 * n / 6))
            root.after(16, lambda: tb_fade(n + 1))

    def tb_z(target):
        """띠를 1:1 창(target) 바로 위 층에 놓는다. 1:1 창이 맨 위 창이면 띠도 맨 위, 아니면 보통 층에서 그 창 바로 위.
        다른 창이 1:1 창을 덮으면 띠도 같이 덮인다."""
        import ctypes
        u = ctypes.windll.user32
        u.GetWindow.restype = ctypes.c_void_p
        h = tb["win"]._tb_hwnd
        fl = 0x0001 | 0x0002 | 0x0010 | 0x0200             # NOSIZE·NOMOVE·NOACTIVATE·NOOWNERZORDER
        try:
            tgt_top = u.GetWindowLongW(ctypes.c_void_p(target), -20) & 0x8
            me_top = u.GetWindowLongW(ctypes.c_void_p(h), -20) & 0x8
            prev = u.GetWindow(ctypes.c_void_p(target), 3) or 0   # 1:1 창 바로 위 창
            if prev == h and bool(me_top) == bool(tgt_top):
                return                                     # 이미 제자리
            if tgt_top:
                after = -1                                 # 1:1 창이 맨 위 창(전체 화면 등) → 띠도 맨 위
            elif not prev or u.GetWindowLongW(ctypes.c_void_p(prev), -20) & 0x8:
                after = -2                                 # 1:1 창이 보통 층 맨 앞 → 띠는 보통 층 맨 앞(맨 위 고정은 풀림)
            else:
                after = prev                               # 그 사이 → 바로 위 창 밑 = 1:1 창 바로 위
            u.SetWindowPos(ctypes.c_void_p(h), ctypes.c_void_p(after), 0, 0, 0, 0, fl)
        except Exception as e:
            log("단추 띠 층 맞추기 실패", repr(e)[:120])

    def tb_tick():
        """맨 앞이 1:1 창(일반 창 · 바둑판이 띄운 Moonlight)이면 그 창 위 가운데에 띠를, 아니면 숨긴다."""
        import ctypes
        from ctypes import wintypes
        now = time.time()
        if now - tb["t"] < 0.1:
            return
        tb["t"] = now
        if not tb["win"]:
            tb_make()
        u = ctypes.windll.user32
        fg = u.GetForegroundWindow()
        target, ctx, aid = None, None, None
        if big["win"]:
            try:
                bh = int(big["win"].wm_frame(), 16)
            except Exception:
                bh = 0
            if bh and fg == bh and not u.IsIconic(bh):
                target, ctx, aid = bh, "big", big["aid"]
        if not target and fg:
            pid, maid = moon_front()
            if maid:
                target, ctx, aid = fg, "moon", maid
        if fg and fg in (getattr(tb["win"], "_tb_hwnd", 0), getattr(tb["tip"], "_tb_hwnd", 0)) and (tb["drag"] or tb["down"]):
            return                                         # 띠를 누르는 중 — 그대로
        r = wintypes.RECT()
        u.MonitorFromRect.restype = ctypes.c_void_p
        if not target and tb.get("last"):                  # 다른 창을 눌러도 1:1 창이 화면에 보이는 동안은 띠를 계속 (사용자 요청 12-12 '상시')
            h0, c0, a0 = tb["last"]
            if u.IsWindow(h0) and u.IsWindowVisible(h0) and not u.IsIconic(h0) and u.GetWindowRect(h0, ctypes.byref(r)) \
                    and u.MonitorFromRect(ctypes.byref(r), 0) and (c0 != "big" or big["win"]):
                target, ctx, aid = h0, c0, a0
        if not target or u.IsIconic(target):
            if tb["shown"] and big["win"]:                 # 큰 창이 열려 있는데 띠가 숨음 — 왜인지 남긴다 (12-12 '상단바 자주 없어짐')
                b = ctypes.create_unicode_buffer(80)
                u.GetClassNameW(fg, b, 80)
                p = wintypes.DWORD()
                u.GetWindowThreadProcessId(fg, ctypes.byref(p))
                log("단추 띠 숨음", "앞 창 %s pid %d" % (b.value, p.value), "큰 창 최소화" if target and u.IsIconic(target) else "")
            tb["last"] = None
            tb_hide()
            return
        tb["last"] = (target, ctx, aid)
        if tb["shown"]:                                    # 띠는 1:1 창 바로 위 — 다른 창이 앞에 오면 띠도 같이 뒤로 (12-14 사용자 요청)
            tb_z(target)
        u.GetWindowRect(target, ctypes.byref(r))
        with lock:
            a = next((x for x in st["agents"] if x["id"] == aid), None)
        no, nm = (a["no"] or 0, a["name"]) if a else (0, "")
        changed = (no, nm) != (tb["no"], tb["name"])
        tb["no"], tb["name"] = no, nm
        tb["ctx"] = ctx
        if tb["drag"] or (tb["down"] and now - tb.get("down_t", 0) < 2):   # 끄는 중·단추를 누르고 있는 중엔 띠를 옮기지 않는다 (누른 곳과 뗀 곳이 달라져 안 먹었다)
            return
        sk = (no, nm, tb.get("mini"), tb_scale())          # 띠 크기만 필요 — 1초에 10번 다시 그리지 않고 바뀔 때만 (12-13)
        if tb.get("sz_key") != sk:
            tb["sz_key"], tb["sz_im"] = sk, tb_render(no, nm, tb["hover"], tb["down"])[0]
        im = tb["sz_im"]
        class MI(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                        ("dwFlags", wintypes.DWORD)]
        mi = MI()
        mi.cbSize = ctypes.sizeof(MI)
        mtop = r.top
        m = u.MonitorFromRect(ctypes.byref(r), 2)
        if m and u.GetMonitorInfoW(ctypes.c_void_p(m), ctypes.byref(mi)):
            mtop = mi.rcMonitor.top
        cl, cr_, ctop = r.left, r.right, r.top             # 창 안쪽(제목줄 아래 그림 칸) — 창을 작게 하면 띠도 그 창 안 맨 위로 (12-12 사용자 요청)
        cc, pt = wintypes.RECT(), wintypes.POINT(0, 0)
        if u.GetClientRect(target, ctypes.byref(cc)) and u.ClientToScreen(target, ctypes.byref(pt)) and cc.right > 0:
            cl, cr_, ctop = pt.x, pt.x + cc.right, pt.y
        top = max(ctop, mtop)                              # 위가 모니터 밖이면 모니터 꼭대기
        if tb.get("osd_st"):                               # 이름 글씨가 떠 있는 동안 창을 줄이거나 키우면 따라간다
            try:
                osd_follow(target, cl, cr_, top)
            except Exception:
                pass
        base = ((cl + cr_) // 2, top)                      # 창 안 위 가운데
        tb["base"] = base
        rel = tb["rel"] or (0, 0)
        px = base[0] + rel[0]                              # 가로만 옮긴 자리, 세로는 늘 창 안 맨 위
        half = im.size[0] // 2
        lo, hi = cl + half, cr_ - half                     # 창 밖으로 나가지 않게
        if m and mi.rcMonitor.right > mi.rcMonitor.left:   # 모니터 밖으로도
            lo, hi = max(lo, mi.rcMonitor.left + half), min(hi, mi.rcMonitor.right - half)
        px = base[0] if lo > hi else min(max(px, lo), hi)  # 창이 띠보다 좁으면 가운데
        pos = (px, top)
        tb["pos"] = pos
        x, y = int(pos[0]) - im.size[0] // 2, int(pos[1]) - tb_yoff()
        if tb["shown"] != (x, y) or changed:
            first = not tb["shown"]
            tb["shown"] = (x, y)
            if first:                                      # 흐려졌다 나타나기(6번 다시 그림)는 바쁠 때 느려 보여서 바로 (12-13)
                tb_draw(255)
                tb_z(target)
            else:
                tb_draw()
                tb_tip(None)
            if first or changed:                           # 열거나 넘긴 순간 — 이름을 5초 크게
                try:
                    name_osd(target, no, nm, cl, cr_, top)
                except Exception as e:
                    log("이름 띄우기 실패", repr(e)[:120])

    root.bind("<KeyPress>", lambda e: board_key(e, True))
    root.bind("<KeyRelease>", lambda e: board_key(e, False))

    eater = {"win": None, "job": None}

    def eat_clicks(sec=0.35):
        """한 번 눌러 연 직후 잠깐, 두 번 누르던 버릇의 두 번째 클릭이 새로 뜬 화면(그 PC 게임)에 가지 않게 받아 버린다.
        거의 투명한 맨 위 창이 화면 전체를 덮었다가 치운다 (앞 창·키보드는 그대로)."""
        import ctypes
        u = ctypes.windll.user32
        try:
            if not eater["win"]:
                w = tk.Toplevel(root, bg="#000")
                w.overrideredirect(True)
                w.geometry("1x1+-3000+-3000")
                w.update_idletasks()
                h = u.GetParent(w.winfo_id()) or w.winfo_id()
                u.SetWindowLongW(h, -20, u.GetWindowLongW(h, -20) | 0x00080000 | 0x08000000 | 0x80)   # LAYERED·NOACTIVATE·TOOL
                u.SetLayeredWindowAttributes(h, 0, 1, 2)   # 거의 투명 (0 이면 클릭이 통과해 버림)
                eater.update(win=w, h=h)
            vx, vy, vw, vh = (u.GetSystemMetrics(i) for i in (76, 77, 78, 79))
            u.SetWindowPos(eater["h"], ctypes.c_void_p(-1), vx, vy, vw, vh, 0x0010 | 0x0040)   # 맨 위 · NOACTIVATE · SHOW
            if eater["job"]:
                root.after_cancel(eater["job"])
            eater["job"] = root.after(int(sec * 1000), lambda: (
                eater.update(job=None), u.SetWindowPos(eater["h"], 1, -3000, -3000, 1, 1, 0x0010)))
        except Exception as ex:
            log("두 번째 클릭 막기 오류", repr(ex))

    def zoom_up(aid, t0=None):
        """마우스 단추를 손에서 뗀 뒤에 연다 — 누른 채로 1:1 화면이 뜨면 새 화면이 '눌림'만 받고 뗌은 바둑판이 가져가
        그 PC 에서 마우스가 눌린 채 남아 다른 창을 끌고 다녔다 (12-14 사용자)."""
        import ctypes
        t0 = t0 or time.time()
        k = ctypes.windll.user32.GetAsyncKeyState
        if (k(0x01) & 0x8000 or k(0x02) & 0x8000) and time.time() - t0 < 2.0:
            root.after(15, lambda: zoom_up(aid, t0))
            return
        zoom(aid)

    def tile_click(aid):
        """칸은 두 번 눌러야 열린다 (사용자 지시). cfg one_click=true 면 한 번에 열림."""
        select(aid)
        if cfg.get("one_click", False):
            zoom_up(aid)
            eat_clicks()

    def select(aid):
        sel[0] = aid
        msel_paint()

    def tile_edge(k):
        """칸 테두리 색 — 옮기는 중: 집은 칸 = 산호색, 놓을 칸 = 흰색 · 바둑판에서 고른 칸 = 달빛 금색 · 지금 고른 한 칸 = 빨강."""
        d = msel["drag"]
        if d and d.get("src") and d["on"]:
            if k == d["src"]:
                return MVC["acc"]
            if k == msel["arr_hit"]:
                return "#ffffff"
        return MVC["moon"] if k in msel["ids"] else SEL if k == sel[0] else BG

    def msel_paint():
        for k, c in cells.items():
            c["frame"].configure(highlightbackground=tile_edge(k))

    # ── 바둑판에서 여러 PC 고르기 (12-21 사용자: 윈도우 폴더처럼 Ctrl·Shift·끌기) — 고른 동안 자리 단추는 이 PC 들만 누른다.
    #    한 번 누르기·두 번 눌러 열기는 예전 그대로. 위 줄 [고른 PC 몇 대 ✕] 를 누르면 풀린다. ──
    # ── 칸 끌어서 자리 바꾸기 (12-21 사용자) — [칸 옮기기] 를 켰을 때만: 칸을 끌어 다른 칸에 놓으면 두 PC 의 바둑판 번호를 맞바꾼다.
    #    꺼져 있으면 끌기는 위의 여러 PC 고르기. 켤 때마다 꺼진 채로 시작 (실수 방지) ──
    arr_tag = pill_btn(tabbar, "↔ 칸 옮기기", lambda: arr_toggle(), font=("맑은 고딕", 10, "bold"))
    arr_tag.pack(side="left", padx=(14, 0), pady=3)

    def arr_toggle():
        msel["arr"] = not msel["arr"]
        arr_tag.configure(text="✔ 칸 옮기기 마치기" if msel["arr"] else "↔ 칸 옮기기")
        pill_paint(arr_tag, MVC["acc"] if msel["arr"] else MVC["btn"])
        spot["fit_w"] = 0
        spot_fit()
        spot_say("칸 옮기기 — 칸을 끌어 다른 칸에 놓으면 두 PC 자리(번호)가 바뀝니다. 다 했으면 [칸 옮기기 마치기]" if msel["arr"]
                 else "칸 옮기기 끝", 30 if msel["arr"] else 4)

    def arr_swap(a_id, b_id):
        """두 PC 의 바둑판 번호를 맞바꿔 중계에 보냄 — 중계가 기억하고 같은 아이디 바둑판 모두에 새 순서가 간다."""
        with lock:
            ag = {a["id"]: dict(a) for a in st["agents"]}
        a, b = ag.get(a_id), ag.get(b_id)
        if not a or not b or a_id == b_id:
            return False
        if not a["no"] or not b["no"]:
            spot_say("번호가 없는 칸이 있어 못 바꿨습니다 — 칸 오른쪽 클릭 → [번호 정리] 를 먼저 해 주세요", 8)
            return False
        if not st["sock"]:
            spot_say("지금 서버에 연결돼 있지 않습니다 — 다시 붙은 뒤에 해 주세요", 6)
            return False
        items = [{"id": a_id, "no": b["no"], "name": a["name"]}, {"id": b_id, "no": a["no"], "name": b["name"]}]
        try:
            with slock:
                send_msg(st["sock"], T_RENAME, json.dumps({"set": items}, ensure_ascii=False).encode("utf-8"))
        except Exception as e:
            spot_say("보내지 못했습니다: %r" % e, 6)
            return False
        log("칸 옮기기", a["name"], a["no"], "↔", b["name"], b["no"])
        spot_say("'%s'(%d번) ↔ '%s'(%d번) 자리를 바꿨습니다" % (a["name"][:20], a["no"], b["name"][:20], b["no"]), 6)
        return True

    msel_tag = pill_btn(tabbar, "", lambda: msel_set(set()), col=MVC["moon"], fg="#111", font=("맑은 고딕", 10, "bold"))

    def msel_set(ids, say=True):
        ids = set(ids)
        changed = ids != msel["ids"]
        msel["ids"] = ids
        msel_paint()
        if ids:
            msel_tag.configure(text="고른 PC %d대  ✕" % len(ids))
            pill_paint(msel_tag)
            if not msel_tag.winfo_manager():
                msel_tag.pack(side="left", padx=(14, 0), pady=3)
        else:
            msel_tag.pack_forget()
        if changed:
            spot_paint()                                   # 자리 단추의 '몇 대' 도 고른 PC 수로
            if say:
                spot_say("바둑판에서 %d대 고름 — 자리 단추가 이 PC 들만 누릅니다 (위 [고른 PC ✕] 로 풀기)" % len(ids) if ids
                         else "바둑판 고르기 풀림 — 자리 단추는 단추마다 정한 PC 를 누릅니다", 6)

    def tile_down(e, k):
        ctrl, shift = e.state & 4, e.state & 1
        msel["drag"] = {"x": e.x_root, "y": e.y_root, "on": False, "ctrl": ctrl, "base": set(msel["ids"])}
        order = list(cells)
        if shift and msel["anchor"] in order and k in order:   # Shift = 마지막으로 누른 칸부터 여기까지 (Ctrl+Shift = 더하기)
            lo, hi = sorted((order.index(msel["anchor"]), order.index(k)))
            msel_set((msel["ids"] if ctrl else set()) | set(order[lo:hi + 1]))
            return "break"
        msel["anchor"] = k
        if ctrl:                                           # Ctrl = 하나씩 더하기·빼기
            msel_set(msel["ids"] ^ {k})
            return "break"
        if msel["arr"]:                                    # [칸 옮기기] 켬 — 이 칸을 집음
            msel["drag"]["src"] = k
        tile_click(k)

    def tile_motion(e):
        d = msel["drag"]
        if not d:
            return
        if not d["on"] and abs(e.x_root - d["x"]) + abs(e.y_root - d["y"]) < 12:
            return
        d["on"] = True                                     # 끌기 = 끈 네모에 걸친 칸 모두 (Ctrl+끌기 = 더하기)
        if d.get("src"):                                   # [칸 옮기기]: 마우스 아래 칸 = 놓을 자리
            msel["arr_hit"] = next((k for k, c in cells.items() if
                                    c["frame"].winfo_rootx() <= e.x_root < c["frame"].winfo_rootx() + c["frame"].winfo_width() and
                                    c["frame"].winfo_rooty() <= e.y_root < c["frame"].winfo_rooty() + c["frame"].winfo_height()), None)
            msel_paint()
            return
        lx, hx = sorted((d["x"], e.x_root))
        ly, hy = sorted((d["y"], e.y_root))
        hit = set()
        for k, c in cells.items():
            f = c["frame"]
            x, y = f.winfo_rootx(), f.winfo_rooty()
            if x < hx and x + f.winfo_width() > lx and y < hy and y + f.winfo_height() > ly:
                hit.add(k)
        msel["ids"] = (d["base"] | hit) if d["ctrl"] else hit
        msel_paint()

    def tile_up(e):
        d, msel["drag"] = msel["drag"], None
        if d and d.get("src"):
            hit, msel["arr_hit"] = msel["arr_hit"], None
            msel_paint()
            if d["on"] and hit and hit != d["src"]:
                arr_swap(d["src"], hit)
            return
        if d and d["on"]:
            ids, msel["ids"] = msel["ids"], d["base"]
            msel_set(ids)

    def stream_size():
        """Moonlight 창 크기 — 보는 PC 화면 안에 넉넉히 들어가게 (16:9, 짝수)."""
        if cfg["moon_size"] != "auto":
            return cfg["moon_size"]
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        w = min(sw * 0.8, sh * 0.8 * 16 / 9)
        w = int(w) // 16 * 16
        return "%dx%d" % (w, w * 9 // 16 // 2 * 2)

    # ── 미리 연결: Moonlight 를 PC 마다 미리 띄워 최소화해 두고, 두 번 누르면 그 창을 꺼내기만 한다 ──
    warm = {"hide": set(), "start": {}, "next": {}, "t": 0.0, "ready": 0, "total": 0, "mine": tailscale_ip(),
            "logs": {}, "stuck": {}}

    def moon_stuck_tick(now):
        """화면 밖에 숨겨 둔 Moonlight 가 영상이 막혀 '화면 통째로 다시'만 계속 요청하면 (기록의 queue overflow)
        끈다 — 아무도 안 보는 연결이 같은 곳 회선을 흔들어 보고 있는 화면이 흐려졌다 멈췄다 하므로. 다시 열면 새로 붙는다."""
        import glob, re
        if now - warm.get("t3", 0) < 5:
            return
        warm["t3"] = now
        front = moon_front()[0]
        for pid, lg in list(warm["logs"].items()):
            addr = next((a for a, p in opened.items() if p == pid), None)
            if not addr or not moon_alive(addr):
                warm["logs"].pop(pid, None)
                continue
            if "path" not in lg:                           # 띄운 뒤 새로 생긴 기록 파일이 딱 하나면 그것
                new = set(glob.glob(os.path.join(os.environ.get("TEMP", ""), "Moonlight-*.log"))) - lg["pre"]
                new -= {x.get("path") for x in warm["logs"].values()}   # 다른 연결이 이미 가진 것은 빼고
                pick = None
                if len(new) == 1:
                    pick = new.pop()
                elif new:                                  # 둘 이상 동시에 띄웠으면 — 파일 이름 숫자 = 띄운 시각(초)
                    def gap(f):
                        try:
                            return abs(int(os.path.basename(f)[10:-4]) - lg["t"])
                        except ValueError:
                            return 1e9
                    pick = min(new, key=gap)
                    if gap(pick) > 5:
                        pick = None
                if pick:
                    lg["path"], lg["off"], lg["bad"] = pick, 0, 0
                elif now - lg["t"] > 60:
                    warm["logs"].pop(pid, None)
                continue
            try:
                with open(lg["path"], "rb") as fp:
                    fp.seek(lg["off"])
                    chunk = fp.read()
                lg["off"] += len(chunk)
            except Exception:
                continue
            n = chunk.count(b"queue overflow")
            for pat in (rb"Video stream is (\S+)", rb"Using (\S+) (?:accelerated )?renderer", rb"(\S+) video decoder chosen",
                        rb"Video bitrate: (\d+)", rb"(software decod\w*)"):
                m2 = re.search(pat, chunk)
                if m2:
                    warm.setdefault("fmt", {}).setdefault(addr, []).append(m2.group(1).decode("ascii", "replace"))
            dg = warm.setdefault("diag", {}).setdefault(addr, {})
            for k2, pat in (("빠짐", b"Unrecoverable frame"), ("통째로", b"IDR frame request sent"),
                            ("풀기밀림", b"queue overflow"), ("나쁨", b"Connection status update: 1")):
                c2 = chunk.count(pat)
                if c2:
                    dg[k2] = dg.get(k2, 0) + c2
            lg["bad"] = lg["bad"] + 1 if n >= 10 and pid not in (front, big.get("pid")) and now - lg["t"] > 15 else 0   # 5초에 10번 넘게 = 막힘
            if lg["bad"] >= 2:
                log("막힌 고화질 연결 끔", addr, n)
                try:
                    os.kill(pid, 9)
                except Exception:
                    pass
                warm["logs"].pop(pid, None)
                warm["start"].pop(addr, None)
                warm["stuck"][addr] = warm["stuck"].get(addr, 0) + 1
                if warm["stuck"][addr] >= 2:               # 두 번 막히면 이번에는 미리 연결 안 함
                    moon_failed.add(addr)

    def ts_paths(addrs):
        """Tailscale 이 그 PC 와 바로 붙었는지(직접), 해외 중계 서버를 거치는지(중계) — 거치면 렉이 크다."""
        import subprocess, shutil
        exe = shutil.which("tailscale") or os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Tailscale", "tailscale.exe")
        r = subprocess.run([exe, "status", "--json"], capture_output=True, timeout=5, creationflags=0x08000000)
        d = json.loads(r.stdout.decode("utf-8", "replace"))
        out = {}
        for pe in (d.get("Peer") or {}).values():
            for ip in pe.get("TailscaleIPs") or []:
                if ip in addrs:
                    out[ip] = "직접" if pe.get("CurAddr") else "중계(%s)" % (pe.get("Relay") or "?")
        return out

    def diag_tick(now):
        """30초마다 고화질 끊김 수를 중계 기록으로 (끊김이 있을 때만, 없으면 5분에 한 번)."""
        if now - warm.get("t4", 0) < 30:
            return
        warm["t4"] = now
        dg, warm["diag"] = warm.get("diag") or {}, {}
        alive = [a for a in opened if moon_alive(a)]
        bad = {a: v for a, v in dg.items() if v}
        fmt, warm["fmt"] = warm.get("fmt") or {}, {}
        def bg(addrs):                                     # tailscale 확인은 따로 — 화면 담당 줄을 0.1~0.5초 붙잡아 단축키·띠가 밀렸다
            try:
                warm["paths_bg"] = ts_paths(addrs) if addrs else {}
            except Exception as ex:
                warm["paths_bg"] = {"?": "오류 %r" % ex}
        threading.Thread(target=bg, args=(set(alive),), daemon=True).start()
        paths = {a: v for a, v in (warm.get("paths_bg") or {}).items() if a in alive or a == "?"}   # 지난번 결과
        pnew = paths != warm.get("paths")
        warm["paths"] = paths
        if not bad and not fmt and not pnew and now - warm.get("t5", 0) < 300:
            return
        warm["t5"] = now
        fp = moon_front()[0]
        with lock:
            nm = {a.get("addr"): ("%s" % a["no"]) if a["no"] else a["name"][:8] for a in st["agents"]}
        txt = "보는 %s · 켜진 %d개(%s) · 30초 끊김 %s" % (
            nm.get(next((a for a, p in opened.items() if p == fp), ""), "-"), len(alive),
            ",".join(nm.get(a, a) for a in alive),
            " / ".join("%s %s" % (nm.get(a, a), " ".join("%s%d" % kv for kv in v.items())) for a, v in bad.items()) or "없음") + \
            "".join(" · 형식 %s: %s" % (nm.get(a, a), " ".join(v)) for a, v in fmt.items()) + \
            (" · 길 " + " ".join("%s %s" % (nm.get(a, a), v) for a, v in paths.items()) if paths else "")
        s = st["sock"]
        if s:
            try:
                with slock:
                    send_msg(s, T_DIAG, txt.encode("utf-8"))
            except Exception:
                pass

    def moon_alive(addr):
        pid = opened.get(addr)
        return pid if pid and "moonlight" in MoonKeys.proc_name(pid) else None

    def moon_launch(addr):
        """Moonlight 를 최소화된 채로 띄운다 (앞으로 튀어나오지 않게)."""
        import subprocess
        si = subprocess.STARTUPINFO()
        si.dwFlags |= 1                                    # STARTF_USESHOWWINDOW
        si.wShowWindow = 7                                 # SW_SHOWMINNOACTIVE
        if cfg.get("smooth", True):                        # 부드럽게: 60장, 보는 PC 화면 크기 그대로 (키워도 선명)
            sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
            with lock:                                     # 게임 PC 원래 해상도 그대로 — 줄여 받으면 작은 클라 글씨가 뭉개진다 (12-12 사용자 "작은 화면 흐림")
                ag = next((x for x in st["agents"] if x.get("addr") == addr), None)
                rres = (st.get("stats") or {}).get((ag or {}).get("id"), {}).get("res") if ag else None
            rw = int(rres[0]) if rres and rres[0] > 0 else 2560
            w = int(min(sw, sh * 16 / 9, rw, cfg.get("smooth_w") or 99999)) // 16 * 16   # 끊김은 해상도가 아니라 보내는 양(Mb)이 좌우
            res, fps, kbps = "%dx%d" % (w, w * 9 // 16 // 2 * 2), cfg.get("smooth_fps", 60), cfg.get("smooth_kbps", 8000)
        else:
            res, fps, kbps = stream_size(), cfg["moon_fps"], cfg["moon_kbps"]
        import glob
        pre = set(glob.glob(os.path.join(os.environ.get("TEMP", ""), "Moonlight-*.log")))   # 새로 생기는 기록 파일 = 이 Moonlight 것
        p = subprocess.Popen([cfg["moonlight"], "stream", addr, cfg["moon_app"]] + cfg["moon_args"].split()
                             + ["--resolution", res, "--fps", str(fps),
                                "--bitrate", str(kbps), "--mute-on-focus-loss"]
                             + ([] if cfg.get("moon_vsync") else ["--no-vsync", "--no-frame-pacing"]),   # 화면 맞춰 기다리기 끔 = 누르면 바로 (휠·클릭 반응)
                             startupinfo=si)
        opened[addr] = p.pid
        warm["hide"].add(p.pid)
        warm["logs"][p.pid] = {"pre": pre, "t": time.time()}
        if addr in recent:
            recent.remove(addr)
        recent.append(addr)
        root.after(0, moon_trim)
        warm["start"][addr] = time.time()
        try:                                               # 바둑판을 다시 켜도 이어 쓰게 적어둔다
            with open(OPENED_PATH, "w", encoding="utf-8") as fp:
                json.dump(opened, fp)
        except Exception:
            pass
        return p.pid

    recent = []                                            # 최근에 본 PC 주소 (마지막 = 지금)

    moon_geo = {}                                          # Moonlight 창 테두리 두께 · 마지막으로 보던 자리
    for _k, _n in (("last", "moon_last"), ("delta", "moon_delta2")):   # delta2: 큰 창 윗줄을 없앤 뒤 값   # 바둑판을 다시 켜도 그 자리·크기 그대로
        if isinstance(cfg.get(_n), list) and len(cfg[_n]) == 4:
            moon_geo[_k] = tuple(int(v) for v in cfg[_n])

    def moon_border(h):
        """Moonlight 창의 (왼, 위, 오른, 아래) 테두리 — 그림 칸을 큰 창 그림 칸에 딱 겹치려고."""
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        if not u.IsIconic(h):
            r, c, p = wintypes.RECT(), wintypes.RECT(), wintypes.POINT(0, 0)
            u.GetWindowRect(h, ctypes.byref(r))
            u.GetClientRect(h, ctypes.byref(c))
            u.ClientToScreen(h, ctypes.byref(p))
            if c.right > 50:
                moon_geo["b"] = (p.x - r.left, p.y - r.top, r.right - p.x - c.right, r.bottom - p.y - c.bottom)
        if "b" in moon_geo:
            return moon_geo["b"]
        try:
            r = wintypes.RECT(0, 0, 0, 0)
            u.AdjustWindowRectExForDpi(ctypes.byref(r), u.GetWindowLongW(h, -16), False,
                                       u.GetWindowLongW(h, -20), u.GetDpiForWindow(h) or 96)
            return (-r.left, -r.top, r.right, r.bottom)
        except Exception:
            return (11, 45, 11, 11)

    def mon_rect_at(px, py):
        """그 점이 있는 모니터 전체 (작업 표시줄 포함) (왼, 위, 너비, 높이)."""
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32

        class MI(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                        ("dwFlags", wintypes.DWORD)]
        u.MonitorFromPoint.restype = ctypes.c_void_p
        m = u.MonitorFromPoint(wintypes.POINT(int(px), int(py)), 2)   # 가장 가까운 모니터
        mi = MI()
        mi.cbSize = ctypes.sizeof(MI)
        if not m or not u.GetMonitorInfoW(ctypes.c_void_p(m), ctypes.byref(mi)):
            return None
        r = mi.rcMonitor
        return r.left, r.top, r.right - r.left, r.bottom - r.top

    def win_aumid(h, aid):
        """다른 프로그램 창에도 작업 표시줄 이름표(AppUserModelID)를 단다 — 같은 이름표끼리 한 아이콘에 묶인다."""
        import ctypes, uuid
        from ctypes import wintypes as wt

        class PK(ctypes.Structure):
            _fields_ = [("g", ctypes.c_ubyte * 16), ("pid", wt.DWORD)]

        class PV(ctypes.Structure):
            _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort),
                        ("r3", ctypes.c_ushort), ("p", ctypes.c_wchar_p), ("pad", ctypes.c_void_p)]
        iid = (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID("886d8eeb-8cf2-4446-8d02-cdba1dbdcf99").bytes_le)
        ps = ctypes.c_void_p()
        if ctypes.windll.shell32.SHGetPropertyStoreForWindow(wt.HWND(h), ctypes.byref(iid), ctypes.byref(ps)):
            return False
        vt = ctypes.cast(ps, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        k = PK()
        ctypes.memmove(k.g, uuid.UUID("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3").bytes_le, 16)
        k.pid = 5
        v = PV()
        v.vt, v.p = 31, aid
        ok = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(PK), ctypes.POINTER(PV))(vt[6])(ps, ctypes.byref(k), ctypes.byref(v)) == 0
        ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(vt[7])(ps)        # Commit
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt[2])(ps)       # Release
        return ok

    tbar = {"list": None, "st": {}, "t": 0.0, "aum": set()}

    def tbar_tab(h, show):
        """작업 표시줄에 그 창 칸을 넣는다/뺀다 (ITaskbarList). 뺀 창은 TOOL 표시도 달아 탐색기가 다시 넣지 않게."""
        import ctypes, uuid
        u = ctypes.windll.user32
        if tbar["list"] is None:
            ole = ctypes.windll.ole32
            ole.CoInitialize(None)
            clsid = (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID("56FDF344-FD6D-11d0-958A-006097C9A090").bytes_le)
            iid = (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID("602D4995-B13A-429b-A66E-1935E44F4317").bytes_le)   # ITaskbarList2
            p = ctypes.c_void_p()
            if ole.CoCreateInstance(ctypes.byref(clsid), None, 1, ctypes.byref(iid), ctypes.byref(p)) or not p:
                tbar["list"] = False
                return
            vt = ctypes.cast(p, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(vt[3])(p)     # HrInit
            fn = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p)
            full = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int)(vt[8])
            tbar["list"] = (p, fn(vt[4]), fn(vt[5]), full)                   # AddTab · DeleteTab · MarkFullscreenWindow
        if not tbar["list"]:
            return
        p, add, dele, full = tbar["list"]
        if show is None:                                                     # 전체 화면 표시만
            return full
        full(p, h, 1 if show and cfg.get("moon_full", True) else 0)          # 앞에 오면 작업 표시줄이 그 뒤로 (모니터 전체를 덮게)
        if h not in tbar["aum"]:
            win_aumid(h, "MoonView.Board")                                   # 달(MoonView) 아이콘 묶음 이름표
            tbar["aum"].add(h)
        ex = u.GetWindowLongW(h, -20)
        u.SetWindowLongW(h, -20, (ex & ~0x80) if show else (ex | 0x80))      # WS_EX_TOOLWINDOW
        dele(p, h)
        if show:
            add(p, h)                                                        # 빼고 다시 넣어야 새 이름표(달 아이콘)로 옮겨 간다

    def tbar_tick(now):
        """리모트티처럼: 화면에 띄운 고화질 창만 작업 표시줄의 달(MoonView) 아이콘 안에 PC 이름으로 묶는다.
        숨겨 둔 미리 연결 창과 Moonlight 자체 창은 작업 표시줄에서 뺀다 (Moonlight 아이콘이 따로 늘어나던 것)."""
        if not cfg.get("moon_group", True) or now - tbar["t"] < 0.7:
            return
        tbar["t"] = now
        import ctypes
        u = ctypes.windll.user32
        with lock:
            names = {x.get("addr"): x.get("name") for x in st["agents"] if x.get("addr")}
        seen = set()
        for addr, pid in list(opened.items()):
            if "moonlight" not in MoonKeys.proc_name(pid):
                continue
            sw = MoonKeys.stream_window(pid)
            for h, _ in MoonKeys.windows(pid):
                seen.add(h)
                show = h == sw and not u.IsIconic(h) and bool(ctypes.WINFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint)(('MonitorFromWindow', u))(h, 0))   # 화면(모니터) 위에 있는 화면 창만
                old = tbar["st"].get(h)
                if h == sw and names.get(addr):
                    want = "%s — MoonView" % names[addr]
                    buf = ctypes.create_unicode_buffer(256)
                    u.GetWindowTextW(h, buf, 256)
                    if buf.value != want:                  # 멈춘 Moonlight 에 걸려 바둑판까지 멈추지 않게 0.2초만 기다림
                        r = ctypes.c_size_t()
                        u.SendMessageTimeoutW(ctypes.c_void_p(h), 0x000C, 0, ctypes.c_wchar_p(want), 0x0002, 200, ctypes.byref(r))
                if old != show:
                    tbar_tab(h, show)
                    tbar["st"][h] = show
        for h in list(tbar["st"]):
            if h not in seen:
                del tbar["st"][h]
        for p0 in list(moon_px):
            if p0 not in opened.values():
                del moon_px[p0]
        tbar["aum"] &= seen

    def moon_borderless(h, on):
        """Moonlight 창의 제목줄·테두리를 없앤다/되돌린다. 바뀌었으면 True.
        (Moonlight 자체 전체 화면은 마우스를 창 안에 가두므로 쓰지 않고, 보통 창을 테두리 없이 모니터 크기로 — 리모트티처럼)"""
        import ctypes
        u = ctypes.windll.user32
        s0 = u.GetWindowLongW(h, -16)
        bits = 0x00C00000 | 0x00040000                     # WS_CAPTION · WS_THICKFRAME
        s1 = (s0 & ~bits) if on else (s0 | bits | 0x00080000 | 0x00020000 | 0x00010000)
        if s1 == s0:
            return False
        if u.IsZoomed(h):
            u.ShowWindow(h, 4)                             # 최대화돼 있으면 먼저 보통으로
        u.SetWindowLongW(h, -16, s1)
        return True

    def big_full(win, on, mr=None, park=False):
        """큰 창을 그 창이 있는 모니터 전체로 (테두리 없이, 작업 표시줄까지) / 보통 창(모니터 가운데 80%)으로.
        mr = 맞출 모니터 (안 주면 지금 창이 있는 모니터), park = 크기·모양만 맞추고 자리는 화면 밖 그대로."""
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        try:
            win.update_idletasks()
            h = int(win.wm_frame(), 16)
            r = wintypes.RECT()
            u.GetWindowRect(h, ctypes.byref(r))
            mr = mr or mon_rect_at((r.left + r.right) // 2, (r.top + r.bottom) // 2)
            if not mr:
                return
            if win.state() == "zoomed":
                win.state("normal")
            moon_borderless(h, on)
            if on:
                x, y, w, hh = mr
            else:
                w, hh = int(mr[2] * 0.8), int(mr[3] * 0.8)
                x, y = mr[0] + (mr[2] - w) // 2, mr[1] + (mr[3] - hh) // 2
            if park:
                x, y = r.left, r.top
            u.SetWindowPos(h, 0, x, y, w, hh, 0x0004 | 0x0010 | 0x0020)   # NOZORDER·NOACTIVATE·FRAMECHANGED
            big["full"] = on
            tb_soon()
            try:                                                   # 작업 표시줄이 이 창 뒤로 가게
                fn = tbar_tab(h, None)
                if fn:
                    fn(tbar["list"][0], h, 1 if on else 0)
            except Exception:
                pass
        except Exception as ex:
            log("큰 창 전체 화면 실패", ex)

    def moon_place(h, x, y, w, hh):
        """Moonlight 창을 앞으로 빼앗지 않고 그 자리·크기로 되살린다 (내려 둔 창이어도)."""
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        MoonKeys.no_anim(h)
        framed = 0
        if cfg.get("moon_group", True):                    # 보이기 '전에' 작업 표시줄 칸·전체 화면 표시부터 — 숨김(TOOL) 표시가 남은 채 앞에 오면
            try:                                           # 윈도우가 전체 화면으로 안 봐서 작업 표시줄이 위에 남았다 (12-12 실측)
                tbar_tab(h, True)
                tbar["st"][h] = True
            except Exception:
                pass
        if cfg.get("moon_full", True):                     # 모니터 전체를 덮는다 (작업 표시줄까지) — 그 자리가 있는 모니터
            mr = mon_rect_at(x + w // 2, y + hh // 2)
            if mr:
                x, y, w, hh = mr
                framed = 0x0020 if moon_borderless(h, True) else 0   # SWP_FRAMECHANGED
        if u.IsIconic(h):
            class WP(ctypes.Structure):
                _fields_ = [("length", wintypes.UINT), ("flags", wintypes.UINT), ("showCmd", wintypes.UINT),
                            ("ptMin", wintypes.POINT), ("ptMax", wintypes.POINT), ("rc", wintypes.RECT)]

            class MI(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                            ("dwFlags", wintypes.DWORD)]
            ox = oy = 0
            try:                                           # 내려 둔 창의 자리는 작업 영역 기준이라 그만큼 뺀다
                u.MonitorFromPoint.restype = ctypes.c_void_p
                m = u.MonitorFromPoint(wintypes.POINT(x + w // 2, y + hh // 2), 2)
                mi = MI()
                mi.cbSize = ctypes.sizeof(MI)
                if u.GetMonitorInfoW(ctypes.c_void_p(m), ctypes.byref(mi)):
                    ox, oy = mi.rcWork.left - mi.rcMonitor.left, mi.rcWork.top - mi.rcMonitor.top
            except Exception:
                pass
            wp = WP()
            wp.length = ctypes.sizeof(WP)
            u.GetWindowPlacement(h, ctypes.byref(wp))
            pw, ph = wp.rc.right - wp.rc.left, wp.rc.bottom - wp.rc.top
            if abs(pw - w) <= 8 and abs(ph - hh) <= 8:     # 크기가 거의 같으면 원래 크기 그대로 (아래 설명)
                w, hh = pw, ph
            wp.rc = wintypes.RECT(x - ox, y - oy, x - ox + w, y - oy + hh)
            wp.showCmd, wp.flags = 4, 0                    # SW_SHOWNOACTIVATE
            u.SetWindowPlacement(h, ctypes.byref(wp))
        flags = 0x0010 | 0x0040                            # NOACTIVATE · SHOW
        r = wintypes.RECT()
        if u.GetWindowRect(h, ctypes.byref(r)) and abs(r.right - r.left - w) <= 8 and abs(r.bottom - r.top - hh) <= 8:
            flags |= 0x0001                                # SWP_NOSIZE — Moonlight 는 창 크기가 1픽셀만 바뀌어도 화면을 새로 만들고
        u.SetWindowPos(h, 0, x, y, w, hh, flags | framed)  # 전체 화면을 다시 받아 검게 깜박였다가 흐려진다 (12-12 08:19 실측: 2055→2054)

    def moon_rect(h):
        import ctypes
        from ctypes import wintypes
        r = wintypes.RECT()
        u = ctypes.windll.user32
        u.MonitorFromRect.restype = ctypes.c_void_p
        if h and not u.IsIconic(h) and u.GetWindowRect(h, ctypes.byref(r)):
            if r.right - r.left > 200 and u.MonitorFromRect(ctypes.byref(r), 0):   # 화면 밖(치워 둔 자리)은 빼고
                v = (r.left, r.top, r.right - r.left, r.bottom - r.top)
                if v != moon_geo.get("last"):
                    moon_geo["last"] = v
                    save_cfg_items({"moon_last": list(v)})

    def moon_show(pid):
        """준비된 Moonlight 화면을 앞으로. 큰 창이 떠 있으면 그 아래에 그림 칸을 딱 겹쳐 깔고
        큰 창을 사르르 지워서 넘긴다 (탁 끊기지 않게). 다른 PC 의 Moonlight 는 내려 둔다."""
        warm["hide"].discard(pid)
        h = MoonKeys.stream_window(pid)
        w = big["win"]
        if h and w:
            try:
                lb = big["lbl"]
                lx, ly, lw, lh = lb.winfo_rootx(), lb.winfo_rooty(), lb.winfo_width(), lb.winfo_height()
                bl, bt, br, bb = moon_border(h)
                import ctypes
                cold = bool(ctypes.windll.user32.IsIconic(h))   # 최소화돼 있던 창 — 꺼내면 영상이 잠깐 멈췄다 살아난다
                w.attributes("-topmost", True)             # 큰 창은 잠깐 위에 — Moonlight 를 그 밑에 깐다
                mx, my, mw, mh = lx - bl, ly - bt, lw + bl + br, lh + bt + bb
                moon_place(h, mx, my, mw, mh)
                try:                                       # 큰 창 ↔ Moonlight 창 자리 차이 — 다음에 큰 창을 Moonlight 자리에 딱 맞춰 띄우려고
                    import re
                    g = re.match(r"(\d+)x(\d+)([+-]-?\d+)([+-]-?\d+)", w.geometry())
                    if g and w.state() != "zoomed":
                        W2, H2, X2, Y2 = (int(v.replace("+", "")) for v in g.groups())
                        dl = (X2 - mx, Y2 - my, W2 - mw, H2 - mh)
                        if dl != moon_geo.get("delta"):
                            moon_geo["delta"] = dl
                            save_cfg_items({"moon_delta2": list(dl)})
                except Exception:
                    pass
            except Exception as ex:
                log("겹치기 오류", repr(ex))
                return moon_finish(pid)
            big["pid"], big["fade"] = None, pid
            aid, t0 = big["aid"], time.time()
            send_focus(None)                               # 큰 사진 그만 — 넘어가는 동안 회선을 고화질에 (다른 PC 로 바꾸면 다시 요청됨)
            big["req"] = 0
            import ctypes
            u32 = ctypes.windll.user32
            fh, ex0 = None, 0
            try:                                           # 사라지는 동안 큰 창은 보이기만 — 클릭·키는 밑에 깔린 Moonlight 로 바로 (중계 거치지 않음)
                release_all()
                fh = int(w.wm_frame(), 16)
                ex0 = u32.GetWindowLongW(fh, -20)
                u32.SetWindowLongW(fh, -20, ex0 | 0x80000 | 0x20)   # WS_EX_LAYERED · WS_EX_TRANSPARENT
                u32.SetLayeredWindowAttributes(fh, 0, 255, 2)
                MoonKeys.force_front(h)                    # 큰 창은 맨 위 고정이라 그대로 보이고, 입력만 Moonlight 가 받는다
            except Exception as ex:
                log("클릭 넘기기 오류", repr(ex))

            def step():
                if big["win"] is not w or big["aid"] != aid or big.get("fade") != pid:   # 그새 닫거나 다른 PC 로
                    try:
                        if big["win"] is w:
                            if fh:
                                u32.SetWindowLongW(fh, -20, ex0)   # 큰 창이 다시 클릭을 받게
                            w.attributes("-alpha", 1.0)
                            w.attributes("-topmost", False)
                    except Exception:
                        pass
                    moon_hide(pid)
                    return
                t = time.time() - t0 - float(cfg.get("fade_wait_cold", 1.2) if cold else cfg.get("fade_wait", 0.15))   # Moonlight 가 그림을 그릴 틈
                if t < 0:
                    root.after(16, step)
                    return
                a = 1.0 - t / float(cfg.get("fade_sec", 0.2))
                if a > 0.02:
                    if fh:
                        u32.SetLayeredWindowAttributes(fh, 0, int(255 * a), 2)
                    else:
                        w.attributes("-alpha", a)
                    root.after(16, step)
                    return
                big["fade"] = None
                moon_finish(pid)
            root.after(16, step)
            return
        fp = moon_front()[0]                               # 방금 크기를 바꿨어도 그 최신 자리로
        if fp and fp != pid and fp in opened.values():
            moon_rect(MoonKeys.stream_window(fp))
        if h and moon_geo.get("last"):                     # Moonlight → Moonlight: 보던 자리 그대로
            moon_place(h, *moon_geo["last"])
        moon_finish(pid)

    def moon_finish(pid):
        if zw.get("t0"):
            log("고화질로 넘어감", zw.get("name", ""), "%.1f초" % (time.time() - zw["t0"]))
            zw["t0"] = None
        import ctypes
        u = ctypes.windll.user32
        addr = next((a for a, p in opened.items() if p == pid), None)
        for a2, p2 in list(opened.items()):                # 다른 PC 화면은 화면 밖에 치워 둔다 (끊지 않음 — 다시 열면 바로)
            if p2 != pid and "moonlight" in MoonKeys.proc_name(p2):
                moon_away(p2)                              # 먼저 치운다 — 치우면서 바둑판이 앞을 가져가도 아래에서 다시 Moonlight 를 앞으로
        MoonKeys.bring_front(pid)
        moon_rect(MoonKeys.stream_window(pid))
        big_close()
        if addr:
            if addr in recent:
                recent.remove(addr)
            recent.append(addr)
            if addr not in moon_ok:                        # 고화질이 잘 붙은 PC — 다음부터 미리 연결해도 오류 창이 안 뜬다
                moon_ok.add(addr)
                save_cfg_items({"moon_ok": sorted(moon_ok)})
            moon_trim()
            root.after(int(cfg.get("prefetch_after", 20000)), lambda: moon_prefetch(addr))   # 다음 PC 미리 연결은 20초 뒤 — 바로 하면 막 연 화면과 동시에 붙어 초반에 멈칫·흐림 (12-12 09:08 실측)

    moon_ok = set(cfg.get("moon_ok") or [])

    def moon_prefetch(addr):
        """지금 보는 PC 의 이전·다음 PC 를 미리 연결해 화면 밖에 둔다 — ← → 로 넘기면 흐린 큰 창 없이 바로 고화질.
        한 번이라도 잘 붙었던 PC 만 (안 붙는 PC 는 Moonlight 오류 창이 뜰 수 있어서)."""
        if not cfg.get("prefetch", True) or not os.path.exists(cfg["moonlight"]):
            return
        if not opened.get(addr) or moon_front()[0] != opened.get(addr):   # 그새 다른 화면으로 갔으면 안 함
            return
        ags = ordered()
        i = next((k for k, x in enumerate(ags) if x.get("addr") == addr), None)
        if i is None or len(ags) < 2:
            return
        warm["keep"] = {addr}
        for j in (i + warm.get("dir", 1),):               # 넘기던 방향의 다음 PC 하나만 (앞뒤 둘 다 하면 숨긴 연결이 회선·게임 PC 를 더 씀)
            a2 = ags[j % len(ags)].get("addr")
            if not a2 or a2 == warm["mine"] or a2 in moon_failed:
                continue
            warm["keep"].add(a2)
            if a2 in moon_ok and not moon_alive(a2):
                moon_launch(a2)

    def moon_trim():
        """숨겨 둔 Moonlight 는 최근 몇 대만 — 오래된 것부터 끊는다 (회선·게임 PC 부담). 보는 PC 와 그 앞뒤는 남긴다."""
        keep = max(1, int(cfg.get("smooth_keep", 2)))   # 보는 PC + 1 — 숨긴 연결도 회사 회선·화면 풀기를 같이 써 보는 화면이 끊김
        alive = [a for a in recent if moon_alive(a)]
        ks = set(warm.get("keep", ())) | {hov["addr"]}       # 보는 PC·앞뒤·마우스 올려 미리 연결한 PC 는 남긴다
        if recent:                                         # 방금 띄운 것 = 지금 열려는 PC — 절대 끄지 않는다 (큰 창이 사진에 갇혔던 원인)
            ks.add(recent[-1])
        fp = moon_front()[0]
        ks |= {a for a, p in opened.items() if p in (fp, big.get("pid"))}
        with lock:
            ks |= {x.get("addr") for x in st["agents"] if big["win"] and x["id"] == big.get("aid")}
        for a in [x for x in alive if x not in ks][:max(0, len(alive) - keep)]:
            log("숨긴 고화질 끔 (개수 넘음)", a)
            try:
                os.kill(opened[a], 9)
            except Exception:
                pass
            recent.remove(a)

    def warm_tick():
        import ctypes
        u = ctypes.windll.user32
        now = time.time()
        for pid in list(warm["hide"]):                     # 숨겨둘 창은 뜨는 대로 치워 둔다 — 화면 창은 화면 밖(최소화 아님)
            if "moonlight" not in MoonKeys.proc_name(pid):
                warm["hide"].discard(pid)
                continue
            sw = MoonKeys.stream_window(pid)
            for h, _ in MoonKeys.windows(pid):
                if h == sw and moon_park(h):
                    continue
                if not u.IsIconic(h):
                    MoonKeys.no_anim(h)
                    u.ShowWindowAsync(h, 7)
        moon_stuck_tick(now)
        try:
            tbar_tick(now)
        except Exception as ex:
            log("작업 표시줄 묶기 오류", repr(ex))
        fp0 = moon_front()[0]
        if big["win"] or (fp0 and fp0 in opened.values()):
            warm["seen_t"] = now                           # 1:1 화면을 보는 중
        elif now - warm.setdefault("seen_t", now) > float(cfg.get("hide_idle", 90)):
            for a3, p3 in list(opened.items()):            # 바둑판만 90초 넘게 — 숨겨 둔 고화질은 다 끈다 (마우스 올린 것만 빼고)
                if a3 != hov["addr"] and moon_alive(a3):
                    log("안 보는 고화질 끔", a3)
                    try:
                        os.kill(p3, 9)
                    except Exception:
                        pass
                    if a3 in recent:
                        recent.remove(a3)
            warm["seen_t"] = now
        if hov["addr"] and now - hov["t"] > float(cfg.get("hover_keep", 20)):
            hover_drop()
        try:
            diag_tick(now)
        except Exception as ex:
            log("고화질 상태 보고 오류", repr(ex))
        try:
            mv = (moon_front()[1] or "", id(st["sock"]))      # 중계에 다시 붙었으면 다시 알린다
            if mv != warm.get("moonv") and st["sock"]:
                with slock:
                    send_msg(st["sock"], T_MOONV, mv[0].encode("utf-8"))
                warm["moonv"] = mv
        except Exception:
            warm.pop("moonv", None)
        if now - warm.get("t6", 0) > 2:                    # 지나간 PC 의 숨긴 고화질 정리 — 새로 띄울 때만 하면 계속 남아 있었다 (12-11 17·18·19)
            warm["t6"] = now
            moon_trim()
        try:                                               # 보는 고화질은 CPU 를 먼저 (집 PC 는 리니지 27개와 같이 돌아 밀렸다), 숨긴 미리 연결은 양보
            fp1 = moon_front()[0]
            live = tuple(sorted(p for a, p in opened.items() if moon_alive(a)))
            hi = {fp1, big.get("fade"), big.get("pid")}    # 앞 창 · 큰 창에서 넘어오는 중인 것
            if (tuple(sorted(x for x in hi if x in live)), live) != warm.get("prio"):
                warm["prio"] = (tuple(sorted(x for x in hi if x in live)), live)
                for p in live:
                    set_prio(p, 0x80 if p in hi else 0x4000)   # HIGH / BELOW_NORMAL
        except Exception as ex:
            log("고화질 우선순위 오류", repr(ex))
        if now - warm.get("t2", 0) > 2:                    # 최소화돼 버린 고화질 창(창의 _ 단추 등)도 화면 밖으로 — 최소화로 두면 회선을 흔든다
            warm["t2"] = now
            fp = moon_front()[0]                           # 보는 고화질 창을 옮기거나 키웠으면 그 자리를 기억 (다음에도 거기에)
            if fp and fp in opened.values() and not big.get("fade"):
                moon_rect(MoonKeys.stream_window(fp))
            for a2, p2 in list(opened.items()):
                h2 = moon_alive(a2) and MoonKeys.stream_window(p2)
                if h2 and u.IsIconic(h2):
                    moon_park(h2)
        if not cfg["warm"]:                                # 미리 연결(이전·다음 PC)이 붙었는지 — 30초 넘게 안 붙으면 끄고 다시 안 함
            for addr, t0 in list(warm["start"].items()):
                pid = moon_alive(addr)
                if not pid or MoonKeys.stream_window(pid):
                    warm["start"].pop(addr, None)
                elif now - t0 > 30:
                    try:
                        os.kill(pid, 9)
                    except Exception:
                        pass
                    warm["start"].pop(addr, None)
                    moon_failed.add(addr)
        if now - warm.get("vt", 0) >= 2:                   # TCP 화면으로 보는 PC 의 남은 Moonlight 연결 — 안 보고 있으면 끈다 (게임 PC 회선을 나눠 써서)
            warm["vt"] = now
            front = moon_front()[0]
            with lock:
                ags = {x.get("addr"): x for x in st["agents"]}
            for a2, p2 in list(opened.items()):
                if p2 in (front, big.get("pid"), big.get("fade")) or not moon_alive(a2) or not vid_ok(ags.get(a2)):
                    continue
                try:
                    os.kill(p2, 9)
                    log("남은 Moonlight 끔 (TCP 화면 PC)", a2)
                except Exception:
                    pass
        if now - warm["t"] < 2 or not cfg["warm"] or not os.path.exists(cfg["moonlight"]):
            return
        warm["t"] = now
        with lock:
            addrs = [a["addr"] for a in sorted(st["agents"], key=lambda a: (a["no"] or 9999, a["name"]))
                     if a["online"] and a.get("addr") and a["addr"] != warm["mine"]]
        ready, launched = 0, False
        for addr in addrs:
            pid = moon_alive(addr)
            if pid:
                if MoonKeys.stream_window(pid):
                    ready += 1
                elif now - warm["start"].get(addr, now) > 45:   # 45초가 지나도 안 붙음 (페어링 안 됨 등) — 5분 쉬었다가
                    try:
                        os.kill(pid, 9)
                    except Exception:
                        pass
                    warm["start"].pop(addr, None)
                    warm["next"][addr] = now + 300
                continue
            if warm["start"].pop(addr, None):              # 방금까지 있었는데 꺼짐 (Ctrl+Alt+Shift+Q 등) — 30초 뒤 다시
                warm["next"][addr] = now + 30
            if not launched and now >= warm["next"].get(addr, 0):
                moon_launch(addr)                          # 한 번에 하나씩 (2초 간격)
                launched = True
        warm["ready"], warm["total"] = ready, len(addrs)

    def warm_stop():
        """바둑판을 닫으면 미리 연결도 끊는다 (회선을 계속 쓰지 않게)."""
        for addr in list(opened):
            pid = moon_alive(addr)
            if pid:
                try:
                    os.kill(pid, 9)
                except Exception:
                    pass
        root.destroy()

    # ── ⇆ 파일 주고받기 창 (리모트티 '싱글 파일전송' 처럼: 왼쪽 로컬 장치 · 오른쪽 원격 PC) ──
    fwins = {}
    frid = [0]

    def file_req(aid, hdr, data=b"", timeout=20):
        """원격 PC 에 파일 일 하나를 부탁하고 결과를 기다린다 (일꾼 스레드에서만 부른다)."""
        import queue
        s = st["sock"]
        if not s:
            raise RuntimeError("중계에 연결돼 있지 않습니다")
        with lock:
            frid[0] += 1
            rid = frid[0]
        q = queue.Queue()
        st["fwait"][rid] = q
        try:
            hdr = dict(hdr, id=aid, rid=rid)
            with slock:
                send_msg(s, T_FILE, file_pack(hdr, data))
            try:
                h, d = q.get(timeout=timeout)
            except queue.Empty:
                raise RuntimeError("그 PC 가 대답이 없습니다 (꺼졌거나 옛 버전)")
        finally:
            st["fwait"].pop(rid, None)
        if h.get("err"):
            raise RuntimeError(h["err"])
        return h, d

    def fsize(n):
        if n < 1024:
            return "%d Bytes" % n
        for u_ in ("KB", "MB", "GB", "TB"):
            n /= 1024.0
            if n < 1024 or u_ == "TB":
                return ("%.2f %s" % (n, u_)).replace(".00 ", " ")
        return ""

    def ficons():
        """폴더 · 파일 · 드라이브 · 위로 작은 그림 (한 번만 만든다)."""
        if fwins.get("_icons"):
            return fwins["_icons"]
        from PIL import Image, ImageDraw, ImageTk
        S = 4
        n = int(18 * tb_scale())

        def mk(kind):
            im = Image.new("RGBA", (18 * S, 18 * S), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            if kind in ("dir", "up"):
                d.rounded_rectangle([1 * S, 3 * S, 8 * S, 7 * S], radius=1.5 * S, fill=(234, 179, 8))
                d.rounded_rectangle([1 * S, 5 * S, 17 * S, 15.5 * S], radius=1.8 * S, fill=(250, 204, 21))
                d.rectangle([1 * S, 6 * S, 17 * S, 7 * S], fill=(253, 224, 71))
                if kind == "up":
                    d.line([(9 * S, 13.5 * S), (9 * S, 8 * S)], fill=(133, 77, 14), width=int(1.6 * S))
                    d.line([(6 * S, 10.5 * S), (9 * S, 7.5 * S), (12 * S, 10.5 * S)], fill=(133, 77, 14),
                           width=int(1.6 * S), joint="curve")
            elif kind == "drive":
                d.rounded_rectangle([1 * S, 5 * S, 17 * S, 14 * S], radius=2 * S, fill=(148, 163, 184))
                d.rounded_rectangle([1 * S, 5 * S, 17 * S, 9 * S], radius=2 * S, fill=(203, 213, 225))
                d.ellipse([13 * S, 10.5 * S, 15 * S, 12.5 * S], fill=(34, 197, 94))
            else:
                d.polygon([(3.5 * S, 1.5 * S), (11 * S, 1.5 * S), (15 * S, 5.5 * S), (15 * S, 16.5 * S), (3.5 * S, 16.5 * S)],
                          fill=(255, 255, 255), outline=(148, 163, 184))
                d.polygon([(11 * S, 1.5 * S), (11 * S, 5.5 * S), (15 * S, 5.5 * S)], fill=(226, 232, 240),
                          outline=(148, 163, 184))
                for yy in (8.5, 11, 13.5):
                    d.line([(6 * S, yy * S), (12.5 * S, yy * S)], fill=(203, 213, 225), width=S)
            return ImageTk.PhotoImage(im.resize((n, n), Image.LANCZOS))
        fwins["_icons"] = {k: mk(k) for k in ("dir", "up", "drive", "file")}
        return fwins["_icons"]

    def file_window(aid):
        from tkinter import ttk, messagebox
        with lock:
            a = next((x for x in st["agents"] if x["id"] == aid), None)
        if not a:
            return
        if not a["online"]:
            messagebox.showinfo("MoonView", "%s — 지금 꺼져 있어 파일을 주고받을 수 없습니다." % a["name"])
            return
        if ver_tuple(a.get("ver")) < ver_tuple(FILE_VER):
            messagebox.showinfo("MoonView", "%s 은(는) 옛 버전이라 파일을 주고받을 수 없습니다.\\n"
                                            "자동 업데이트(30분 안)가 된 뒤 다시 해 주세요." % a["name"])
            return
        old = fwins.get(aid)
        if old is not None and old.winfo_exists():
            old.deiconify()
            MoonKeys.force_front(int(old.wm_frame(), 16))
            return
        sc = tb_scale()
        win = tk.Toplevel(root, bg="#ffffff")
        fwins[aid] = win
        who = "%s%s" % ("%d번 " % a["no"] if a["no"] else "", a["name"])
        win.title("싱글 파일전송  %s" % who)
        W, H = int(1320 * sc), int(780 * sc)
        rx, ry, rw, rh = root.winfo_rootx(), root.winfo_rooty(), root.winfo_width(), root.winfo_height()
        W, H = min(W, max(900, rw - 40)), min(H, max(560, rh - 40))
        win.geometry("%dx%d+%d+%d" % (W, H, rx + max(0, (rw - W) // 2), ry + max(0, (rh - H) // 2)))
        win.minsize(820, 480)
        ic = ficons()
        stl = ttk.Style(win)
        stl.configure("F.Treeview", font=("맑은 고딕", 10), rowheight=int(26 * sc), background="#ffffff",
                      fieldbackground="#ffffff", borderwidth=0)
        stl.configure("F.Treeview.Heading", font=("맑은 고딕", 10, "bold"), background="#f8fafc", foreground="#334155",
                      relief="flat", padding=(4, 6))
        stl.map("F.Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", "#0f172a")])
        stl.configure("F.Horizontal.TProgressbar", troughcolor="#e2e8f0", background="#22c55e", thickness=int(10 * sc))
        body = tk.Frame(win, bg="#ffffff")
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1, uniform="p")
        body.columnconfigure(2, weight=1, uniform="p")
        body.rowconfigure(0, weight=1)
        tk.Frame(body, bg="#e2e8f0", width=1).grid(row=0, column=1, sticky="ns", pady=10)
        # 아래 상태 줄
        foot = tk.Frame(win, bg="#f8fafc", height=int(40 * sc))
        foot.pack(fill="x", side="bottom")
        tk.Frame(win, bg="#e2e8f0", height=1).pack(fill="x", side="bottom")
        msg = tk.Label(foot, bg="#f8fafc", fg="#475569", font=("맑은 고딕", 10), anchor="w", padx=14,
                       text="파일을 고르고 [업로드] (이 PC → %s) 나 [다운로드] (%s → 이 PC) 를 누르세요. "
                            "Ctrl·Shift 로 여러 개 고르기." % (who, who))
        msg.pack(side="left", fill="x", expand=True, pady=8)
        bar_v = tk.DoubleVar(value=0)
        pbar = ttk.Progressbar(foot, style="F.Horizontal.TProgressbar", variable=bar_v, maximum=1000, length=int(260 * sc))
        stop_b = tk.Button(foot, text="취소", font=("맑은 고딕", 9, "bold"), bg="#fee2e2", fg="#b91c1c", relief="flat",
                           padx=12, cursor="hand2", activebackground="#fecaca")
        job = {"run": False, "cancel": False, "p": None}

        def busy(on):
            job["run"] = on
            if on:
                stop_b.pack(side="right", padx=(6, 12), pady=8)
                pbar.pack(side="right", pady=8)
            else:
                stop_b.pack_forget()
                pbar.pack_forget()

        stop_b.configure(command=lambda: job.update(cancel=True))

        def bg(fn, done):
            """오래 걸릴 수 있는 일은 따로 돌리고, 끝나면 화면 쪽에서 done(결과, 오류)."""
            box = {}

            def run():
                try:
                    box["r"] = fn()
                except Exception as e:
                    box["e"] = e
            th = threading.Thread(target=run, daemon=True)
            th.start()

            def chk():
                if th.is_alive():
                    win.after(40, chk)
                elif win.winfo_exists():
                    done(box.get("r"), box.get("e"))
            win.after(40, chk)

        def nav_btn(parent, txt, cmd, tip):
            b = tk.Label(parent, text=txt, bg="#ffffff", fg="#64748b", font=("Segoe UI Symbol", 13), padx=7,
                         cursor="hand2")
            b.bind("<Enter>", lambda e: b.configure(bg="#f1f5f9", fg="#1d4ed8"))
            b.bind("<Leave>", lambda e: b.configure(bg="#ffffff", fg="#64748b"))
            b.bind("<ButtonRelease-1>", lambda e: cmd())
            return b

        def act_btn(parent, txt, cmd, up):
            b = tk.Label(parent, text=txt, font=("맑은 고딕", 11, "bold"), cursor="hand2", padx=18, pady=5,
                         bg="#eff6ff" if up else "#f0fdf4", fg="#1d4ed8" if up else "#15803d",
                         highlightthickness=1, highlightbackground="#bfdbfe" if up else "#bbf7d0")
            norm, hov = ("#eff6ff", "#dbeafe") if up else ("#f0fdf4", "#dcfce7")
            b.bind("<Enter>", lambda e: b.configure(bg=hov))
            b.bind("<Leave>", lambda e: b.configure(bg=norm))
            b.bind("<ButtonRelease-1>", lambda e: cmd())
            return b

        def make_pane(col, remote):
            P = {"remote": remote, "path": "", "hist": [], "items": {}, "home": ""}
            fr = tk.Frame(body, bg="#ffffff")
            fr.grid(row=0, column=col, sticky="nsew", padx=(14, 8) if col == 0 else (8, 14), pady=(4, 0))
            head = tk.Frame(fr, bg="#ffffff")
            head.pack(fill="x", pady=(10, 8))
            ttl = tk.Frame(head, bg="#ffffff")
            dot = tk.Canvas(ttl, width=int(30 * sc), height=int(30 * sc), bg="#ffffff", highlightthickness=0)
            r_ = int(15 * sc)
            dot.create_oval(1, 1, 2 * r_ - 1, 2 * r_ - 1, fill="#2563eb" if remote else "#16a34a", outline="")
            dot.create_text(r_, r_, text="⇆" if remote else "⌂", fill="#ffffff", font=("Segoe UI Symbol", 11, "bold"))
            t1 = tk.Label(ttl, text="원격  " + who if remote else "로컬 장치  (이 PC)", bg="#ffffff",
                          fg="#1d4ed8" if remote else "#15803d", font=("맑은 고딕", 13, "bold"))
            if remote:
                ttl.pack(side="right")
                t1.pack(side="left", padx=(0, 8))
                dot.pack(side="left")
                act_btn(head, "⬇  다운로드", lambda: transfer(False), False).pack(side="left")
            else:
                ttl.pack(side="left")
                dot.pack(side="left")
                t1.pack(side="left", padx=(8, 0))
                act_btn(head, "⬆  업로드", lambda: transfer(True), True).pack(side="right")
            nav = tk.Frame(fr, bg="#ffffff")
            nav.pack(fill="x", pady=(0, 6))
            for txt, fn in (("←", lambda: go_back(P)), ("↑", lambda: go(P, parent_of(P["path"]))),
                            ("⌂", lambda: go(P, "")), ("⟳", lambda: go(P, P["path"], keep=True))):
                nav_btn(nav, txt, fn, "").pack(side="left")
            pv = tk.StringVar()
            cb = ttk.Combobox(nav, textvariable=pv, font=("맑은 고딕", 10))
            cb.pack(side="left", fill="x", expand=True, padx=(8, 0), ipady=3)
            cb.bind("<Return>", lambda e: go(P, pv.get().strip()))
            cb.bind("<<ComboboxSelected>>", lambda e: go(P, pv.get().strip()))
            tf = tk.Frame(fr, bg="#e2e8f0")
            tf.pack(fill="both", expand=True)
            tv = ttk.Treeview(tf, columns=("size", "date"), style="F.Treeview", selectmode="extended")
            for c_, t_ in (("#0", "파일명"), ("size", "크기"), ("date", "수정날짜")):   # 누르면 그 기준으로 정렬, 한 번 더 누르면 거꾸로 (12-14 사용자)
                tv.heading(c_, text=t_, anchor="w" if c_ == "#0" else "center", command=lambda c_=c_: set_sort(P, c_))
            tv.column("#0", width=int(330 * sc), stretch=True)
            tv.column("size", width=int(95 * sc), anchor="e", stretch=False)
            tv.column("date", width=int(140 * sc), anchor="center", stretch=False)
            vs = ttk.Scrollbar(tf, orient="vertical", command=tv.yview)
            tv.configure(yscrollcommand=vs.set)
            vs.pack(side="right", fill="y", padx=(0, 1), pady=1)
            tv.pack(side="left", fill="both", expand=True, padx=(1, 0), pady=1)
            tv.tag_configure("dir", foreground="#0f172a")
            tv.tag_configure("file", foreground="#334155")
            tv.tag_configure("up", foreground="#b45309")
            tv.bind("<Double-1>", lambda e: open_row(P, tv.identify_row(e.y)))
            tv.bind("<Return>", lambda e: open_row(P, tv.focus()))
            tv.bind("<BackSpace>", lambda e: go(P, parent_of(P["path"])))
            tv.bind("<F5>", lambda e: go(P, P["path"], keep=True))
            P.update(tv=tv, pv=pv, cb=cb)
            return P

        def parent_of(p):
            if not p or p == "::drives":
                return "::drives"
            q = p.rstrip("\\\\/")
            if len(q) <= 2:                                # C: → 드라이브 목록
                return "::drives"
            d = os.path.dirname(q)
            return d + "\\\\" if len(d) == 2 else d

        def fs(P, hdr, data=b"", timeout=20):
            if P["remote"]:
                return file_req(aid, hdr, data, timeout)
            h, d = file_op(hdr, data)
            if h.get("err"):
                raise RuntimeError(h["err"])
            return h, d

        def go(P, path, keep=False, quiet=False):
            prev = P["path"]

            def done(r, e):
                if e:
                    msg.configure(text="⚠ " + str(e), fg="#b91c1c")
                    return
                h = r[0]
                if not keep and prev and prev != h["path"]:
                    P["hist"].append(prev)
                P["path"] = h["path"]
                P["home"] = h.get("home") or P["home"]
                show(P, h, quiet)
            bg(lambda: fs(P, {"op": "list", "path": path}), done)

        def go_back(P):
            if P["hist"]:
                p = P["hist"].pop()
                go(P, p, keep=True)

        SORT_KEY = {"#0": "name", "size": "size", "date": "date"}
        SORT_TXT = {"#0": "파일명", "size": "크기", "date": "수정날짜"}

        def set_sort(P, col):
            """머리글을 누름 — 같은 칸이면 순서만 뒤집고, 다른 칸이면 그 기준으로 (날짜·크기는 새것·큰 것부터, 이름은 가나다순).
            고른 것은 기억해 다음에 창을 열 때도 그대로."""
            k = SORT_KEY[col]
            cur = P.get("sort") or tuple(cfg.get("file_sort") or ("name", False))
            P["sort"] = (k, not cur[1]) if cur[0] == k else (k, k != "name")
            try:
                cfg["file_sort"] = list(P["sort"])
                save_cfg_items({"file_sort": list(P["sort"])})
            except Exception:
                pass
            if P.get("last"):
                show(P, P["last"], quiet=True)

        def show(P, h, quiet=False):
            tv = P["tv"]
            P["last"] = h
            k, desc = P.get("sort") or tuple(cfg.get("file_sort") or ("name", False))
            P["sort"] = (k, desc)
            for c_, kk in SORT_KEY.items():               # 지금 기준인 머리글에 ▲▼
                tv.heading(c_, text=SORT_TXT[c_] + ((" ▼" if desc else " ▲") if kk == k else ""))
            tv.delete(*tv.get_children())
            P["items"] = {}
            drives = h["path"] == "::drives"
            P["pv"].set("내 PC (드라이브)" if drives else h["path"])
            vals = list(P["cb"]["values"] or ())
            if not drives and h["path"] not in vals:
                P["cb"]["values"] = ([h["path"]] + vals)[:15]
            if not drives:
                tv.insert("", "end", iid="..", text="  ..", image=ic["up"], values=("", ""), tags=("up",))
            items = sorted(h["items"], key=lambda x: x[0].casefold())   # 같은 값끼리는 이름순
            if not drives and k == "date":
                items.sort(key=lambda x: x[3] or 0, reverse=desc)
            elif not drives and k == "size":
                items.sort(key=lambda x: x[2] or 0, reverse=desc)
            elif desc:
                items.reverse()
            items.sort(key=lambda x: not x[1])             # 폴더는 늘 위 (탐색기처럼)
            for i, (name, isd, size, mt) in enumerate(items):
                iid = "i%d" % i
                P["items"][iid] = (name, isd, size)
                tv.insert("", "end", iid=iid, text="  " + name,
                          image=ic["drive" if drives else ("dir" if isd else "file")],
                          values=("" if isd else fsize(size),
                                  time.strftime("%Y-%m-%d %H:%M", time.localtime(mt)) if mt else ""),
                          tags=("dir" if isd else "file",))
            n_d = sum(1 for x in items if x[1])
            if not quiet:                                  # 다 보낸 뒤 새로고침할 땐 '끝' 안내를 덮지 않는다
                msg.configure(fg="#475569", text="%s — 폴더 %d개 · 파일 %d개" % (
                    "원격 " + who if P["remote"] else "로컬 장치", n_d, len(items) - n_d))

        def open_row(P, iid):
            if not iid:
                return
            if iid == "..":
                go(P, parent_of(P["path"]))
                return
            it = P["items"].get(iid)
            if it and it[1]:
                go(P, it[0] if P["path"] == "::drives" else os.path.join(P["path"], it[0]))

        def transfer(up):
            if job["run"]:
                return
            src, dst = (L, R) if up else (R, L)
            pick = [src["items"][i] for i in src["tv"].selection() if i in src["items"]]
            if not pick:
                msg.configure(fg="#b91c1c", text="⚠ %s 쪽에서 보낼 파일이나 폴더를 먼저 고르세요." %
                              ("왼쪽(로컬 장치)" if up else "오른쪽(원격)"))
                return
            if src["path"] == "::drives" or dst["path"] == "::drives":
                msg.configure(fg="#b91c1c", text="⚠ 드라이브 목록에서는 주고받을 수 없습니다. 폴더로 들어가세요.")
                return
            have = {v[0].casefold() for v in dst["items"].values()}
            dup = [n for n, _, _ in pick if n.casefold() in have]
            if dup and not messagebox.askyesno(
                    "같은 이름이 있습니다", "보낼 곳에 같은 이름이 %d개 있습니다 (%s%s).\\n덮어쓸까요?" % (
                        len(dup), ", ".join(dup[:3]), " …" if len(dup) > 3 else ""), parent=win):
                return
            sdir, ddir = src["path"], dst["path"]
            me = a.get("addr") and a["addr"] == warm["mine"] or a["id"].upper() == socket.gethostname().upper()
            if me and os.path.normcase(os.path.abspath(sdir)) == os.path.normcase(os.path.abspath(ddir)):
                msg.configure(fg="#b91c1c", text="⚠ 이 PC 자신의 같은 폴더끼리는 주고받을 수 없습니다. 한쪽 폴더를 바꾸세요.")
                return
            job.update(cancel=False, p={"txt": "준비 중…", "frac": 0.0})
            busy(True)

            def work():
                jobs = []
                for name, isd, size in pick:
                    sp = os.path.join(sdir, name)
                    if isd:
                        h, _ = fs(src, {"op": "walk", "path": sp}, timeout=60)
                        if not h["files"]:
                            fs(dst, {"op": "mkdir", "path": os.path.join(ddir, name)})
                        for rel, sz in h["files"]:
                            jobs.append((os.path.join(sp, rel), os.path.join(ddir, name, rel), sz))
                    else:
                        jobs.append((sp, os.path.join(ddir, name), size))
                total = max(1, sum(j[2] for j in jobs))
                done_b, t0 = 0, time.time()
                for k, (sp, dp, sz) in enumerate(jobs):
                    off = 0
                    while True:
                        try:
                            if job["cancel"]:
                                raise RuntimeError("취소했습니다")
                            gh, data = fs(src, {"op": "get", "path": sp, "off": off, "n": FILE_CHUNK}, timeout=60)
                            last = off + len(data) >= gh["size"] or not data
                            fs(dst, {"op": "put", "path": dp, "off": off, "last": last, "mtime": gh.get("mtime")},
                               data, timeout=60)
                        except Exception:
                            if off:
                                try:
                                    fs(dst, {"op": "drop", "path": dp}, timeout=10)
                                except Exception:
                                    pass
                            raise
                        off += len(data)
                        done_b += len(data)
                        el = max(0.001, time.time() - t0)
                        job["p"] = {"frac": done_b / total, "txt": "%s %d/%d · %s · %s / %s · %s/초" % (
                            "⬆ 업로드" if up else "⬇ 다운로드", k + 1, len(jobs), os.path.basename(sp),
                            fsize(done_b), fsize(total), fsize(int(done_b / el)))}
                        if last:
                            break
                return len(jobs), done_b, time.time() - t0

            def tick():
                if job["run"] and win.winfo_exists():
                    p = job["p"] or {}
                    bar_v.set(p.get("frac", 0) * 1000)
                    msg.configure(fg="#0f172a", text=p.get("txt", ""))
                    win.after(120, tick)

            def done(r, e):
                busy(False)
                go(dst, dst["path"], keep=True, quiet=True)
                if e:
                    msg.configure(fg="#b91c1c", text="⚠ 멈춤: %s" % e)
                else:
                    n, b, t = r
                    msg.configure(fg="#15803d", text="✔ %s 끝 — 파일 %d개 · %s · %.1f초" % (
                        "업로드" if up else "다운로드", n, fsize(b), t))
            tick()
            bg(work, done)

        L, R = make_pane(0, False), make_pane(2, True)

        def close():
            if job["run"] and not messagebox.askyesno("MoonView", "아직 보내는 중입니다. 그만두고 닫을까요?", parent=win):
                return
            job["cancel"] = True
            fwins.pop(aid, None)
            win.destroy()
        win.protocol("WM_DELETE_WINDOW", close)
        win.bind("<Escape>", lambda e: close())
        go(L, "")
        go(R, "")
        win.update_idletasks()
        try:
            MoonKeys.no_anim(int(win.wm_frame(), 16))
            MoonKeys.force_front(int(win.wm_frame(), 16))
        except Exception:
            pass
        win.focus_force()

    moon_px = {}

    def moon_video(pid):
        """그 Moonlight 창에 진짜 게임 그림이 나왔나 — 창 그림을 몰래 찍어(PrintWindow, 화면 밖이어도 됨, 0.02초) 본다.
        창(SDL)은 첫 화면보다 최대 6.5초 먼저 생겨 검거나 흰 채로 있다. 기록 파일은 늦게 쓰이고(9초),
        받은 데이터 양은 시작 때 22대 정보를 받느라 많아서 둘 다 틀렸다 (12-12 실측). 모르면 None."""
        import ctypes
        from ctypes import wintypes as wt
        now = time.time()
        c = moon_px.get(pid)
        if c and now - c[0] < 0.12:
            return c[1]
        h = MoonKeys.stream_window(pid)
        if not h:
            return False
        u, g = ctypes.windll.user32, ctypes.windll.gdi32
        vp = ctypes.c_void_p
        r = wt.RECT()
        if not u.GetWindowRect(vp(h), ctypes.byref(r)) or r.right - r.left < 16 or r.bottom - r.top < 16:
            return None
        W, H = r.right - r.left, r.bottom - r.top
        g.CreateCompatibleDC.restype = g.CreateCompatibleBitmap.restype = g.SelectObject.restype = vp
        u.GetDC.restype = vp
        sdc = u.GetDC(None)
        mdc, sm = g.CreateCompatibleDC(vp(sdc)), g.CreateCompatibleDC(vp(sdc))
        bmp, sb = g.CreateCompatibleBitmap(vp(sdc), W, H), g.CreateCompatibleBitmap(vp(sdc), 16, 9)
        res = None
        try:
            o1, o2 = g.SelectObject(vp(mdc), vp(bmp)), g.SelectObject(vp(sm), vp(sb))
            if u.PrintWindow(vp(h), vp(mdc), 2):           # PW_RENDERFULLCONTENT — D3D 화면도 찍힘
                g.SetStretchBltMode(vp(sm), 4)             # HALFTONE — 칸마다 평균
                g.StretchBlt(vp(sm), 0, 0, 16, 9, vp(mdc), 0, int(H * 0.04), W, int(H * 0.92), 0x00CC0020)
                g.GetPixel.restype = wt.DWORD
                br = []
                for y in range(9):
                    for x in range(16):
                        p0 = g.GetPixel(vp(sm), x, y)
                        br.append(((p0 & 255) + (p0 >> 8 & 255) + (p0 >> 16 & 255)) / 3)
                br.sort()
                res = br[-8] - br[8] > 25                  # 칸마다 밝기가 다름 = 그림 (온통 검정·흰색이면 아직)
            g.SelectObject(vp(mdc), vp(o1))
            g.SelectObject(vp(sm), vp(o2))
        finally:
            for o in (bmp, sb):
                g.DeleteObject(vp(o))
            for d in (mdc, sm):
                g.DeleteDC(vp(d))
            u.ReleaseDC(None, vp(sdc))
        moon_px[pid] = (now, res)
        return res

    def moon_ready(pid):
        """고화질로 넘겨도 되나 = 화면 창이 있고 첫 화면도 받았다 (기록을 못 읽으면 창만 보고)."""
        return bool(MoonKeys.stream_window(pid)) and moon_video(pid) is not False

    def zoom(aid):
        """두 번 누르면: 미리 연결된 고화질 화면을 바로 앞으로. 아직 준비 중이면 큰 창으로 먼저 보여주고 넘긴다."""
        zw["n"] += 1                                       # 앞서 기다리던 다른 PC 는 그만 (F7·F8 연달아 — 지나간 PC 가 다시 튀어나오지 않게)
        zw["wait"] = False
        with lock:
            a = next((x for x in st["agents"] if x["id"] == aid), None)
        if not a or not a["online"]:
            status.configure(text="%s — 지금 꺼져 있어 열 수 없습니다" % (a or {}).get("name", aid))
            hold[0] = time.time() + 5
            return
        addr = a.get("addr", "")
        smooth = (cfg["warm"] or cfg.get("smooth", True)) and os.path.exists(cfg["moonlight"]) \
            and addr and addr != warm["mine"] and addr not in moon_failed and not vid_ok(a)   # TCP 화면이면 Moonlight 안 씀
        pid = moon_alive(addr) if smooth else None
        if addr and addr == hov["addr"]:                   # 마우스를 올려 미리 연결한 PC 를 연다 — 이제 끄지 않음
            hov.update(addr=None, pid=None)
        zw["t0"], zw["name"] = time.time(), a["name"]
        if pid and moon_ready(pid):
            log("열기", a["name"], "미리 연결돼 바로 고화질")
            moon_show(pid)
            status.configure(text="%s — 부드러운 화면 (Moonlight)" % a["name"])
        elif pid and not big["win"] and moon_geo.get("last") and time.time() - warm["start"].get(addr, 0) < 8:
            status.configure(text="%s — 여는 중…" % a["name"])      # 고화질이 거의 붙음 — 흐린 큰 창을 거치지 않고 바로
            log("열기", a["name"], "고화질 붙기 기다림")
            zw["wait"] = True
            zoom_wait(a, pid, time.time(), 0.0, zw["n"])
            return
        else:
            log("열기", a["name"], "큰 창 먼저" + ("" if smooth else " (고화질 없음)"))
            big_open(a)
            if smooth:
                moon_open()
            status.configure(text="%s — 큰 창에서 바로 조작하세요%s" % (
                a["name"], " · 부드러운 화면 준비 중 (약 5초)" if smooth else ""))
        hold[0] = time.time() + 5

    moon_failed = set()                                    # Moonlight 가 안 붙는 PC (페어링 안 됨 등) — 바둑판을 다시 켤 때까지 큰 창만

    zw = {"n": 0, "wait": False}                           # 고화질이 붙기를 기다리는 중 (번호가 바뀌면 그 기다림은 버림)

    def zoom_wait(a, pid, t0, seen, n):
        """미리 연결 중인 고화질이 1.2초 안에 붙으면 바로 그걸로 (흐린 큰 창 → 고화질 넘어가는 순간이 없게).
        안 붙으면 예전처럼 큰 창 먼저."""
        now = time.time()
        if n != zw["n"]:                                   # 그새 다른 PC 로 넘어감
            return
        if big["win"] or "moonlight" not in MoonKeys.proc_name(pid):
            zw["wait"] = False
            if not big["win"]:
                zoom(a["id"])
            return
        if moon_ready(pid):
            seen = seen or now
            if now - seen >= 0.1:                          # 첫 화면이 그려질 틈 (이제 첫 화면을 받은 걸 보고 오니 짧게)
                zw["wait"] = False
                moon_show(pid)
                status.configure(text="%s — 부드러운 화면 (Moonlight)" % a["name"])
                hold[0] = now + 5
                return
        elif now - t0 > float(cfg.get("hover_wait", 1.2)):
            zw["wait"] = False
            fp = moon_front()[0]                           # 보던 고화질은 치우고 큰 창으로
            if fp and fp in opened.values():
                moon_hide(fp)
            big_open(a)
            moon_open()
            status.configure(text="%s — 큰 창에서 바로 조작하세요 · 부드러운 화면 준비 중" % a["name"])
            hold[0] = now + 5
            return
        root.after(40, lambda: zoom_wait(a, pid, t0, seen, n))

    # ── 칸에 마우스를 올려 두면 그 PC 고화질을 미리 연결 (두 번 누를 땐 이미 준비돼 바로 고화질) — 한 번에 1대, 안 열면 끔 ──
    hov = {"job": None, "addr": None, "pid": None, "t": 0.0}

    def hover_enter(aid):
        if hov["job"]:
            root.after_cancel(hov["job"])
        hov["job"] = root.after(int(cfg.get("hover_ms", 300)), lambda: hover_go(aid))

    def hover_leave():
        if hov["job"]:
            root.after_cancel(hov["job"])
            hov["job"] = None

    def hover_go(aid):
        hov["job"] = None
        if not cfg.get("hover_prefetch", True) or not os.path.exists(cfg["moonlight"]) or big["win"]:
            return
        with lock:
            a = next((x for x in st["agents"] if x["id"] == aid), None)
        addr = (a or {}).get("addr", "")
        if not a or not a["online"] or not addr or addr == warm["mine"] or addr in moon_failed or addr not in moon_ok \
                or vid_ok(a):
            return                                         # 한 번이라도 잘 붙었던 PC 만 · TCP 화면 PC 는 미리 연결 안 함 (안 붙는 PC 는 오류 창이 뜰 수 있어서)
        if moon_alive(addr):
            return
        if hov["addr"] and hov["addr"] != addr:
            hover_drop()
        hov.update(addr=addr, pid=moon_launch(addr), t=time.time())

    def hover_drop():
        """마우스만 올렸다가 안 연 미리 연결을 끈다 (보는 중·앞뒤 미리 연결이면 남긴다)."""
        addr, pid = hov["addr"], hov["pid"]
        hov.update(addr=None, pid=None)
        if not addr or opened.get(addr) != pid or not moon_alive(addr):
            return
        if pid in (moon_front()[0], big.get("pid"), big.get("fade")) or addr in warm.get("keep", ()):
            return
        try:
            os.kill(pid, 9)
        except Exception:
            pass
        if addr in recent:
            recent.remove(addr)

    def moon_open():
        """큰 창이 보고 있는 PC 의 고화질(Moonlight) — 준비됐으면 바로, 아니면 준비되는 대로 넘어간다."""
        if not big["win"]:
            return
        with lock:
            a = next((x for x in st["agents"] if x["id"] == big["aid"]), None)
        addr = (a or {}).get("addr", "")
        if not addr or addr == warm["mine"] or vid_ok(a):
            return
        if not os.path.exists(cfg["moonlight"]):
            return
        pid = moon_alive(addr) or moon_launch(addr)
        if MoonKeys.stream_window(pid):
            moon_show(pid)
            return
        big.update(pid=pid, seen=0.0, moon_t=time.time())
        big["cap"].configure(fg="#ffd34d", text="%s — 바로 조작할 수 있습니다" % a["name"])

    # ── 큰 창: 두 번 누르면 바로 뜨고, 마우스·키보드가 그 PC 로 바로 간다 ──
    big = {"win": None}

    # ── TCP 화면 (리모트티 방식): 게임 PC 가 동영상으로 압축해 TCP 로 — 받아서 풀고 큰 창에 바로 그린다 ──
    #    F7·F8 이 바로 선명하게 넘어가게: 보는 PC 의 앞·뒤 PC 는 1초에 VID_IDLE 장씩 '미리 받기'로 이어 두었다가,
    #    넘어가는 순간 60장으로 올리고 갖고 있던 마지막 장을 바로 그린다 (흐린 사진을 거치지 않음)
    VID_IDLE = 4
    vid = {"live": False, "bytes": 0, "info": {}, "ended": 0.0, "av": None, "t_draw": 0.0,
           "streams": {}, "show": None, "ngen": 0}

    def vid_ok(a):
        """이 PC 를 TCP 화면으로 볼 수 있는지 (켜 둠 · 수신 PC 새 버전 · 이 PC 자신 아님 · 여기 PyAV 있음)."""
        if not a or not cfg.get("vid", True) or ver_tuple(a.get("ver") or "0") < ver_tuple(VID_MIN):
            return False
        if not (st["stats"].get(a["id"]) or {}).get("av"):  # 그 PC 에 PyAV 가 아직 (까는 중·실패) — 예전 방식으로
            return False
        if a.get("addr") and a["addr"] == warm["mine"] or a["id"].upper() == socket.gethostname().upper():
            return False
        if vid["av"] is None:
            try:
                import av  # noqa: F401
                vid["av"] = True
            except ImportError:
                vid["av"] = False
                threading.Thread(target=lambda: vid.update(av=True if ensure_av() else None), daemon=True).start()
        return bool(vid["av"])

    def vid_draw(fr):
        """푼 한 장을 창 크기에 맞춰 줄이고(늘리고) 윈도우가 창에 바로 그린다 — 받는 일꾼에서 (Tk 를 거치지 않음)."""
        import ctypes
        from ctypes import wintypes
        if not big["win"]:
            return
        W, H = big["W"], big["H"]
        vid["res"] = (fr.width, fr.height)
        r = min(W / fr.width, H / fr.height)
        dw, dh = max(2, int(fr.width * r)), max(2, int(fr.height * r))
        disp = ((W - dw) // 2, (H - dh) // 2, dw, dh)
        vid["hold"] = 0.0
        big["crop_off"] = 0.0
        if disp != big.get("drawn"):
            olog("TCP", "%dx%d" % (fr.width, fr.height), "창 %dx%d" % (W, H), "그린 칸", disp)
        if gpu_ok():                                       # 그래픽카드로 — CPU 로 줄이지 않고 화면 갱신에 맞춰 그린다 (리모트티와 같은 길)
            gpu["job"] = (fr, disp, big["hwnd"], W, H)
            gpu["jt"] = time.perf_counter()
            if not gpu["th"]:
                gpu["th"] = threading.Thread(target=gpu_run, daemon=True)
                gpu["th"].start()
            gpu["ev"].set()
            big["disp"], big["drawn"], big["ar"] = disp, disp, fr.width / fr.height
            big["n_draw"] += 1
            vid["live"], vid["t_draw"] = True, time.time()
            return
        im = fr.reformat(width=dw, height=dh, format="bgra", interpolation="BICUBIC")
        pl = im.planes[0]
        if not vid.get("gdi"):                             # 저만의 gdi32 — JPEG 그리기가 같은 함수의 인자 모양을 바꿔 가끔 실패했다 (12-12 기록)
            vid["gdi"], vid["usr"] = ctypes.WinDLL("gdi32"), ctypes.WinDLL("user32")
        u, g = vid["usr"], vid["gdi"]
        vp = ctypes.c_void_p
        u.GetDC.restype, u.GetDC.argtypes = vp, [vp]
        u.ReleaseDC.argtypes = [vp, vp]
        g.PatBlt.argtypes = [vp] + [ctypes.c_int] * 4 + [wintypes.DWORD]
        g.SetStretchBltMode.argtypes = [vp, ctypes.c_int]
        g.StretchDIBits.argtypes = [vp] + [ctypes.c_int] * 8 + [vp, vp, wintypes.UINT, wintypes.DWORD]

        class BIH(ctypes.Structure):
            _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                        ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                        ("biSizeImage", wintypes.DWORD), ("x", ctypes.c_long), ("y", ctypes.c_long),
                        ("used", wintypes.DWORD), ("imp", wintypes.DWORD)]
        bi = BIH(ctypes.sizeof(BIH), pl.line_size // 4, -dh, 1, 32, 0, 0, 0, 0, 0, 0)
        dc = u.GetDC(big["hwnd"])
        if not dc:
            return
        try:
            if disp != vid.get("drawn"):                   # 크기가 바뀌면 남은 테두리를 검게
                g.PatBlt(dc, 0, 0, W, H, 0x00000042)
            g.SetStretchBltMode(dc, 3)                     # 이미 창 크기로 맞춰 둠 — 그대로 옮기기만
            g.StretchDIBits(dc, disp[0], disp[1], dw, dh, 0, 0, dw, dh, vp(pl.buffer_ptr), ctypes.byref(bi), 0, 0x00CC0020)
        finally:
            u.ReleaseDC(big["hwnd"], dc)
        vid["drawn"] = disp
        big["disp"], big["drawn"], big["ar"] = disp, disp, fr.width / fr.height
        big["n_draw"] += 1
        vid["live"], vid["t_draw"] = True, time.time()

    gpu = {"ev": threading.Event(), "job": None, "th": None, "ok": None}

    def gpu_ok():
        """큰 화면을 그래픽카드로 그릴 수 있는지 — 처음에 한 번 확인 (SDL2 가 없으면 뒤에서 깔고 그동안은 예전 GDI)."""
        if gpu["ok"] is None:
            gpu["ok"] = False
            threading.Thread(target=lambda: gpu.update(ok=ensure_sdl()), daemon=True).start()
        return gpu["ok"]

    def gpu_hide():
        """TCP 그리기 창을 지금 바로 치운다 (사진으로 넘어가는 순간 빈 화면이 안 끼게)."""
        ch = gpu.get("ch")
        if ch:
            try:
                ctypes.windll.user32.ShowWindow(ctypes.c_void_p(ch), 0)
            except Exception:
                pass

    def gpu_run():
        """그래픽카드로 그리는 일꾼 — 큰 창 안에 그리기 전용 창을 하나 두고 Direct3D 로 그린다.
        CPU 로 줄이지 않고(그래픽카드가 색 바꾸기·크기 맞추기) 모니터 갱신에 맞춰 내보낸다 → 찢김·들쭉날쭉 없음.
        그 창은 꺼 둔 창이라 마우스·키는 원래 큰 창으로 그대로 간다. 받기 일꾼은 풀기만 하고 바로 다음 장을 받는다."""
        import warnings
        from ctypes import wintypes
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            import sdl2
        u, k, vp = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32"), ctypes.c_void_p
        u.CreateWindowExW.restype = vp
        u.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD] + [ctypes.c_int] * 4 + [vp] * 4
        u.DestroyWindow.argtypes = u.IsWindow.argtypes = u.IsWindowVisible.argtypes = [vp]
        u.ShowWindow.argtypes = [vp, ctypes.c_int]
        u.SetWindowPos.argtypes = [vp, vp] + [ctypes.c_int] * 4 + [ctypes.c_uint]
        u.GetWindowLongW.argtypes, u.SetWindowLongW.argtypes = [vp, ctypes.c_int], [vp, ctypes.c_int, ctypes.c_long]
        k.GetModuleHandleW.restype = k.GetCurrentThread.restype = vp

        class WC(ctypes.Structure):
            _fields_ = [("style", ctypes.c_uint), ("proc", vp), ("cx", ctypes.c_int), ("wx", ctypes.c_int), ("inst", vp),
                        ("icon", vp), ("cur", vp), ("bg", vp), ("menu", wintypes.LPCWSTR), ("name", wintypes.LPCWSTR)]
        u.RegisterClassW.argtypes = [ctypes.POINTER(WC)]
        wc = WC(0, ctypes.cast(u.DefWindowProcW, vp).value, 0, 0, k.GetModuleHandleW(None), None, None, None, None, "MoonViewGpu")
        u.RegisterClassW(ctypes.byref(wc))                 # 바탕 칠하기 없음 · 큰 창(다른 일꾼)에 묻는 메시지 없음
        sdl2.SDL_SetHint(b"SDL_RENDER_SCALE_QUALITY", b"linear")
        sdl2.SDL_SetHint(b"SDL_VIDEO_ALLOW_SCREENSAVER", b"1")   # 모니터 절전을 막지 않게
        if sdl2.SDL_Init(sdl2.SDL_INIT_VIDEO) != 0:
            raise RuntimeError(sdl2.SDL_GetError())
        k.SetThreadPriority(vp(k.GetCurrentThread()), 2)   # HIGHEST
        P = ctypes.POINTER(ctypes.c_ubyte)
        g = {"ch": None, "par": None, "win": None, "ren": None, "tex": None, "tsz": None, "csz": None, "vis": False}
        ev = sdl2.SDL_Event()

        def drop():
            if g["tex"]:
                sdl2.SDL_DestroyTexture(g["tex"])
            if g["ren"]:
                sdl2.SDL_DestroyRenderer(g["ren"])
            if g["win"]:
                sdl2.SDL_DestroyWindow(g["win"])
            if g["ch"]:
                u.DestroyWindow(g["ch"])
            if g["par"]:
                vid_prio(False)
            g.update(ch=None, par=None, win=None, ren=None, tex=None, tsz=None, csz=None, vis=False)
            gpu["ch"] = None

        try:
            while gpu["ok"]:
                gpu["ev"].wait(0.01)                       # 쉬는 동안에도 자주 깨어 그리기 창의 메시지를 처리한다 (큰 창이 기다리지 않게)
                gpu["ev"].clear()
                while sdl2.SDL_PollEvent(ctypes.byref(ev)):
                    pass
                job, gpu["job"] = gpu["job"], None
                par = big["hwnd"] if big["win"] else None
                live = bool(par and vid["live"])
                if g["par"] and (g["par"] != par or not u.IsWindow(g["par"])):   # 큰 창이 닫히거나 바뀜
                    drop()
                if g["vis"] and g["ch"] and not u.IsWindowVisible(g["ch"]):   # 다른 일꾼(gpu_hide)이 치움
                    g.update(vis=False, lt=0.0, t0=time.perf_counter(), n=0, gap=0.0)
                if g["vis"] and not live and time.time() >= vid.get("hold", 0.0):   # TCP 화면이 아님(사진으로 보는 중) — 그리기 창을 치운다 (넘기는 중엔 보던 화면 유지)
                    u.ShowWindow(g["ch"], 0)
                    g.update(vis=False, lt=0.0, t0=time.perf_counter(), n=0, gap=0.0)
                if not job or job[2] != par or not u.IsWindow(par):   # 닫히는 중인 창의 장은 버린다
                    continue
                fr, disp, hw, W, H = job
                g["jt"] = gpu.get("jt", time.perf_counter())
                if not g["ch"]:
                    u.SetWindowLongW(hw, -16, u.GetWindowLongW(hw, -16) | 0x02000000)   # 큰 창이 그리기 창 위에 덧칠하지 않게 (CLIPCHILDREN)
                    g["ch"] = u.CreateWindowExW(0x4 | 0x20, "MoonViewGpu", None, 0x40000000 | 0x08000000 | 0x04000000,   # 자식 · 꺼 둠 · 형제 자르기
                                                0, 0, W, H, vp(hw), None, None, None)
                    if not g["ch"]:
                        raise RuntimeError("그리기 창을 못 만듦")
                    g["par"], g["csz"] = hw, (W, H)
                    gpu["ch"] = g["ch"]
                    g["win"] = sdl2.SDL_CreateWindowFrom(vp(g["ch"]))
                    g["ren"] = g["win"] and sdl2.SDL_CreateRenderer(g["win"], -1, sdl2.SDL_RENDERER_ACCELERATED)   # 화면 갱신 기다리기(VSYNC) 안 함 — 창 화면은 윈도우가 어차피 맞춰 그려 찢어짐 없음, 장마다 최대 1/60초 덜 늦게 (12-15 '마우스가 바로 안 따라옴')
                    if not g["ren"]:
                        raise RuntimeError(sdl2.SDL_GetError())
                    sdl2.SDL_StopTextInput()
                    ri = sdl2.SDL_RendererInfo()
                    sdl2.SDL_GetRendererInfo(g["ren"], ctypes.byref(ri))
                    log("그래픽카드로 그리기", ri.name.decode(), W, H)
                    vid_prio(True)                         # 그리는 동안 이 바둑판이 게임 27개에 밀리지 않게 (CPU·그래픽카드 순서 한 칸 위)
                if g["csz"] != (W, H):
                    olog("그리기 창 크기", g["csz"], "→", (W, H))
                    u.SetWindowPos(g["ch"], None, 0, 0, W, H, 0x4 | 0x10)
                    g["csz"] = (W, H)
                nv = fr.format.name == "nv12"              # 그래픽카드로 푼 장 — CPU 로 바꾸지 않고 그대로 올린다
                if not nv and fr.format.name not in ("yuv420p", "yuvj420p"):
                    fr = fr.reformat(format="yuv420p")
                vid["res"] = (fr.width, fr.height)
                cs_ = int(fr.colorspace or 0)              # 색 꼬리표대로 그린다 — 엔비디아 압축은 BT.601(5)로 만드는데 BT.709 로 그려 화면이 어둡게 깜빡였다 (12-22 2.19 뒤)
                ym = 0 if int(fr.color_range or 0) == 2 else (1 if cs_ in (5, 6) else 2)   # SDL: 0 JPEG(전체 밝기) · 1 BT.601 · 2 BT.709
                if g.get("ym") != ym:
                    sdl2.SDL_SetYUVConversionMode(ym)
                    g["ym"], g["tsz"] = ym, None           # 그리는 쪽이 만들 때 정하는 경우도 있어 새로 만든다
                if g["tsz"] != (fr.width, fr.height, nv):
                    if g["tex"]:
                        sdl2.SDL_DestroyTexture(g["tex"])
                    g["tex"] = sdl2.SDL_CreateTexture(g["ren"], sdl2.SDL_PIXELFORMAT_NV12 if nv else sdl2.SDL_PIXELFORMAT_IYUV,
                                                      sdl2.SDL_TEXTUREACCESS_STREAMING, fr.width, fr.height)
                    if not g["tex"]:
                        raise RuntimeError(sdl2.SDL_GetError())
                    g["tsz"] = (fr.width, fr.height, nv)
                if nv:
                    y, cuv = fr.planes
                    sdl2.SDL_UpdateNVTexture(g["tex"], None, ctypes.cast(y.buffer_ptr, P), y.line_size,
                                             ctypes.cast(cuv.buffer_ptr, P), cuv.line_size)
                else:
                    y, cu, cv = fr.planes
                    sdl2.SDL_UpdateYUVTexture(g["tex"], None, ctypes.cast(y.buffer_ptr, P), y.line_size,
                                              ctypes.cast(cu.buffer_ptr, P), cu.line_size, ctypes.cast(cv.buffer_ptr, P), cv.line_size)
                sdl2.SDL_SetRenderDrawColor(g["ren"], 0, 0, 0, 255)
                sdl2.SDL_RenderClear(g["ren"])
                sdl2.SDL_RenderCopy(g["ren"], g["tex"], None, sdl2.SDL_Rect(*disp))
                if live and not g["vis"]:
                    olog("그리기 창 보임", (W, H), "그린 칸", disp)
                    u.ShowWindow(g["ch"], 4)               # SHOWNOACTIVATE
                    g["vis"] = True
                tp = time.perf_counter()
                sdl2.SDL_RenderPresent(g["ren"])
                t = time.perf_counter()                    # 10초마다 실제로 화면에 낸 장 수 · 가장 긴 틈 (부드러움 확인용)
                if g.get("lt"):
                    g["gap"] = max(g.get("gap", 0.0), t - g["lt"])
                    if t - g["lt"] > 0.1 and t - g.get("slog", 0.0) > 0.5:   # 0.1초 넘는 틈 — 화면에 내기(그래픽카드)가 늦었나, 그릴 장이 늦게 왔나
                        g["slog"] = t
                        log("그리기 멈춤: 틈 %.0fms · 화면에 내기 %.0fms · 장 받고 그리기까지 %.0fms" % (
                            (t - g["lt"]) * 1000, (t - tp) * 1000, (t - g.get("jt", t)) * 1000))
                g["lt"], g["n"] = t, g.get("n", 0) + 1
                if t - g.setdefault("t0", t) >= 10:
                    log("그래픽카드 그리기 10초: %.1f장/초 · 가장 긴 틈 %.0fms" % (g["n"] / (t - g["t0"]), g.get("gap", 0) * 1000))
                    g.update(t0=t, n=0, gap=0.0)
        except Exception as e:
            log("그래픽카드 그리기 안 됨 — 예전 방식으로", repr(e)[:150])
            gpu["ok"] = False
        finally:
            try:
                drop()
            except Exception:
                pass
            gpu["th"] = None

    def vid_rate(stm, r, **more):
        """그 연결의 보내기 속도 (60 = 보는 중 · VID_IDLE = 미리 받기) — 게임 PC 에 바로 알린다.
        ab=1: 장 끝에 보낸 때를 붙여 달라 · lv: 화질 단계 (이 PC·길이 밀리면 바둑판이 올린다)."""
        stm["rate"] = r
        sk = stm.get("sock")
        if sk:
            try:
                with stm.get("wl") or threading.Lock():
                    lv_ = lv_eff(stm.get("aid"))       # 바둑판 공통 단계 + 그 PC 만 더 낮춘 만큼 (12-18 2.02 — 공통보다 높게는 시작 안 함)
                    send_msg(sk, T_VID, json.dumps(dict({"fps": r, "ab": 1, "lv": lv_old(lv_), "lv2": lv_}, **more)).encode("utf-8"))
            except Exception:
                pass

    # ── 화질 자동 조절 (12-15 사용자: 나보다 컴퓨터·인터넷 안 좋은 사람도 렉 없게 — 리모트티처럼 화질을 조금 낮춰서라도) ──
    abr = {"lv": 0, "t_chg": 0.0, "good": time.time(), "t_flush": 0.0, "pc": {}, "hit": {}}
    # 단계 두 가지 (12-18 2.02 사용자 '22번 하나가 흐려지면 왜 손도 안 댄 나머지까지 다 흐려지나'):
    #  · abr["lv"] = 바둑판 공통 — 이 PC·인터넷 탓 (여러 PC 에서 밀리거나 이 PC 가 못 풀 때)
    #  · abr["pc"][aid]["x"] = 그 PC 만 더 낮춘 칸 — 한 PC 만 밀릴 때 (실제로 집 바둑판 이틀치 낮춤 87번 중 no19 61·no11 16)
    # 그 PC 의 단계 = 공통 + x. 새로 여는 PC 는 공통부터라 1.98 처럼 원래 크기부터 받다 끊기지 않는다.

    def abr_pc(aid):
        p = abr["pc"].get(aid)
        if p is None:
            p = abr["pc"][aid] = {"x": 0, "t_chg": 0.0, "t_up": 0.0, "good": time.time(), "wait": 8}
        return p

    def lv_eff(aid):
        """그 PC 에 쓸 화질 단계. 안 보는 동안엔 더 낮춘 칸이 2분마다 한 칸씩 풀린다 (부하가 지나갔을 수 있으니)."""
        p = abr["pc"].get(aid)
        x = 0
        if p and p["x"]:
            sh = vid.get("show")
            if not (sh and sh.get("aid") == aid):
                n_ = int((time.time() - p["t_chg"]) // 120)
                if n_ > 0:
                    p["x"], p["t_chg"] = max(0, p["x"] - n_), time.time()
            x = p["x"]
        return min(len(VID_LV) - 1, abr["lv"] + x) if VID_ABR else 0

    def abr_eval(stm, w8, iq):
        """1초마다 감도 조절 (12-17 새로): 장이 길에서 밀리나(보낸 때 → 받은 때) · UDP 로 장을 잃었나 · 이 PC 에서 밀리나(받은 때 → 풀 때).
        크게 밀리면 두 칸, 조금 밀리기 시작하면(두 번 연달아) 한 칸 내린다 — 렉이 커지기 전에. 깨끗하면 8초마다 한 칸 올리고,
        올리자마자 또 밀리면 다음엔 두 배 오래 기다린다 (오락가락하며 렉 나지 않게). 한 칸은 압축 양 10~15% 라 눈에 잘 안 띈다."""
        now = time.time()
        # 화질이 떨어져도 렉은 안 됨 (12-15 사용자) — 평소 흔들림은 6~10ms 라 문턱을 낮게 잡는다
        dec_ = w8["dsum"] / w8["dn"] if w8.get("dn") else 0.0
        netb = w8["nmin"] > 0.06 or w8["nmax"] > 0.25      # 모든 장이 0.06초 넘게 늦음 = 길에 줄이 생김
        # 이 PC 탓은 '모든 장이 줄에서 기다림'(진짜 못 따라감)일 때만 낮춘다 — 풀기 20ms 넘음·가끔 튀는 멈춤으로 낮췄더니
        # 집 PC(게임 28개로 그래픽카드 바쁨)는 1600 으로 줄여도 풀기가 19~28ms 그대로라 흐려지기만 했다 (12-16 사용자 '갑자기 흐릿')
        locb = w8["lmin"] > 0.04
        vr_ = stm.get("vr")
        lost_ = 0
        if vr_ is not None:                                # UDP 로 잃은 장 (다시 받기도 못 해 버린 것 — 화면이 잠깐 멈춘다) · 게임 PC 가 길이 밀려 버리기 시작함
            lost_ = vr_.st["lost"] - stm.get("lost0", vr_.st["lost"]) + vr_.st.get("lag", 0) - stm.get("lag0", vr_.st.get("lag", 0))
            stm["lost0"], stm["lag0"] = vr_.st["lost"], vr_.st.get("lag", 0)
        mild = w8["nmax"] > 0.10 or lost_ > 0              # 길이 막히기 시작 (가끔 한 장 늦는 건 두 번 연달아일 때만)
        abr["mild"] = abr.get("mild", 0) + 1 if mild else 0
        if w8["lmax"] > 0.20 and now - abr["t_flush"] >= 3.0 and now - stm.get("shown_t", 0.0) >= 2.5:   # 이 PC 에 장이 쌓임 — 쌓인 장은 그리지 않고 풀기만 해서 바로 따라잡는다 (연 뒤 2.5초는 안 함)
            abr["t_flush"] = now
            n_ = sum(1 for it_ in list(iq.queue) if it_[0] == T_VID)
            if n_:                                         # 12-23 전엔 버리고 새 키 장을 기다렸다 — 게임 PC 가 압축을 다시 켜느라 2~3초 멈춤('쓰는 중 멈춤'), 0개여도 기다렸다
                stm["catch"] = n_
                log("밀린 장 %d개 — 그리지 않고 풀기만 해서 따라잡음" % n_)
        if not VID_ABR:                                    # 자동 화질 조절 끔 (12-23)
            return
        aid_ = stm.get("aid")
        p_ = abr_pc(aid_)
        top_ = len(VID_LV) - 1
        if netb or locb or abr["mild"] >= 2 or lost_ > 0:
            p_["good"] = now
            hit_ = abr["hit"]
            if now - hit_.get(aid_, 0.0) >= 1.0:
                hit_[aid_] = now
            for k_ in [k_ for k_, t_ in hit_.items() if now - t_ > 120]:
                hit_.pop(k_, None)
            # 공통으로 낮출지: 이 PC 가 못 풀어 줄이 생김(locb) 이거나, 2분 안에 다른 PC 에서도 밀렸으면 = 이 PC·인터넷 탓
            glob_ = locb or any(k_ != aid_ for k_ in hit_)
            step_ = 2 if netb or locb else 1
            why_ = "길 밀림 %.0f~%.0fms · 이 PC 밀림 %.0f~%.0fms · 풀기 %.0fms · 잃은 장 %d" % (
                w8["nmin"] * 1000, w8["nmax"] * 1000, w8["lmin"] * 1000, w8["lmax"] * 1000, dec_ * 1000, lost_)
            if glob_:
                abr["good"] = now
                if abr["lv"] < top_ and now - abr["t_chg"] >= 1.0:
                    if now - abr.get("t_up", 0.0) < 10:    # 올리자마자 다시 밀림 — 이 PC·이 길엔 무리: 다음엔 더 오래 기다렸다 올린다 (오락가락하며 렉 나지 않게)
                        abr["wait"] = min(abr.get("wait", 8) * 2, 60)   # 300 초까지 기다렸더니 흐린 채로 안 돌아왔다 (12-18 베타) — 길어야 1분
                    abr["lv"] = min(top_, abr["lv"] + step_)
                    p_["x"] = min(p_["x"], top_ - abr["lv"])
                    abr["t_chg"] = now
                    abr["mild"] = 0
                    log("화질 낮춤(모든 PC) → 단계 %d" % abr["lv"], big.get("name", ""), why_,
                        "· 밀린 PC %d대" % len(hit_) if not locb else "· 이 PC 가 못 풂")
                    vid_rate(stm, stm["rate"])
            elif abr["lv"] + p_["x"] < top_ and now - p_["t_chg"] >= 1.0:   # 이 PC 만 밀림 = 그 게임 PC·그 PC 길 탓 → 그 PC 만 낮춘다
                if now - p_["t_up"] < 10:
                    p_["wait"] = min(p_["wait"] * 2, 60)
                p_["x"] = min(top_ - abr["lv"], p_["x"] + step_)
                p_["t_chg"] = now
                abr["mild"] = 0
                log("화질 낮춤(이 PC 만) → 단계 %d (공통 %d)" % (abr["lv"] + p_["x"], abr["lv"]), big.get("name", ""), why_)
                vid_rate(stm, stm["rate"])
        elif w8["nmax"] < 0.08 and w8["lmax"] < 0.05:   # 깨끗 (0.04·0.03 은 회사처럼 먼 길에선 거의 안 와서 한 번 내리면 못 올라왔다)
            if p_["x"] > 0:                                # 이 PC 만 낮춘 것부터 푼다
                if now - p_["good"] >= p_["wait"] and now - p_["t_chg"] >= p_["wait"]:
                    p_["x"] -= 1
                    p_["t_chg"] = p_["t_up"] = now
                    log("화질 올림(이 PC) → 단계 %d" % (abr["lv"] + p_["x"]), big.get("name", ""))
                    vid_rate(stm, stm["rate"])
            else:
                if now - p_["good"] >= 300:
                    p_["wait"] = 8
                wt_ = abr.get("wait", 8)
                if abr["lv"] > 0 and now - abr["good"] >= wt_ and now - abr["t_chg"] >= wt_:
                    abr["lv"] -= 1
                    abr["t_chg"] = abr["t_up"] = now
                    log("화질 올림 → 단계 %d" % abr["lv"], big.get("name", ""))
                    vid_rate(stm, stm["rate"])
                elif abr["lv"] == 0 and now - abr["good"] >= 300 and abr.get("wait", 8) > 8:
                    abr["wait"] = 8                        # 5분 내내 깨끗 — 다음에 밀려도 다시 빨리 올라오게
        else:
            abr["good"] = now

    def vid_close(stm):
        stm["alive"] = False
        if vid["streams"].get(stm["aid"]) is stm:
            vid["streams"].pop(stm["aid"], None)
        if vid["show"] is stm:
            vid["show"], vid["live"] = None, False
        sk = stm.get("sock")
        if sk:
            try:
                sk.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass

    def vid_open(aid, rate):
        stm = {"aid": aid, "alive": True, "rate": rate, "sock": None, "last": None, "info": {}, "sent": rate}
        vid["streams"][aid] = stm
        threading.Thread(target=vid_run, args=(stm,), daemon=True).start()
        return stm

    def vid_stop():
        """TCP 화면 모두 끊기 (큰 창 닫음 · 클라 하나만)."""
        vid["ngen"] += 1
        for stm in list(vid["streams"].values()):
            vid_close(stm)
        vid["show"], vid["live"] = None, False

    def vid_start(a):
        """그 PC 를 TCP 화면으로 — 미리 받아 둔 게 있으면 바로 그 장부터 (넘어가는 순간 선명)."""
        prev = vid["show"]
        stm = vid["streams"].get(a["id"])
        if stm and not stm["alive"]:
            stm = None
        vid.update(bytes=0, info=(stm or {}).get("info") or {}, ended=0.0, drawn=None, live=False)
        big["vid_on"], big["vid_retry"] = False, 0.0
        if prev is not None and prev is not stm:
            vid_rate(prev, VID_IDLE)                       # 보던 PC 는 미리 받기로 내림 (앞·뒤가 아니면 아래에서 끊음)
        if stm:
            vid["show"] = stm
            vid_rate(stm, int(cfg.get("vid_fps") or 60))
            stm["sum"] = {"aid": stm["aid"], "t0": time.time(), "pk": 0, "fr": 0, "gap": 0.0, "b": 0, "lt": 0.0, "g200": 0}
            if stm["last"] is not None:
                try:
                    vid_draw(stm["last"])
                except Exception as e:
                    log("TCP 화면 그리기 오류", repr(e)[:120])
            log("TCP 화면 미리 받아 둔 것으로 바로", a["name"])
        else:
            vid["show"] = vid_open(a["id"], int(cfg.get("vid_fps") or 60))
        vid["ngen"] += 1
        n = vid["ngen"]
        root.after(600, lambda: vid_neighbors(a["id"], n))    # 보는 화면이 먼저 붙은 다음에 (1.5초 → 0.6초: 1초에 한 대씩 넘겨도 다음 PC 가 준비되게, 12-15)

    def vid_neighbors(aid, n):
        """보는 PC 의 앞·뒤 PC 만 미리 받기로 이어 두고 나머지는 끊는다."""
        if n != vid["ngen"] or not big["win"] or not cfg.get("vid_pre", True):
            return
        lst = ordered()
        ids = [x["id"] for x in lst]
        want = set()
        if aid in ids and len(ids) > 1:
            i = ids.index(aid)
            for j in (i - 1, i + 1):
                x = lst[j % len(lst)]
                if x["id"] != aid and vid_ok(x):
                    want.add(x["id"])
        for k, stm in list(vid["streams"].items()):
            if stm is not vid["show"] and k not in want:
                vid_close(stm)
        for k in want:
            if k not in vid["streams"]:
                vid_open(k, VID_IDLE)

    def vid_run(stm):
        import av, queue
        s, aid, vr = None, stm["aid"], None
        try:
            s = socket.create_connection((cfg["hub"], cfg["port"]), timeout=10)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
            r0 = stm["rate"]
            send_msg(s, T_HELLO, json.dumps({"role": "vview", "token": cfg["token"], "aid": aid, "ver": VERSION,
                                             "kbps": int(cfg.get("vid_kbps") or 15000),
                                             "fps": int(cfg.get("vid_fps") or 60), "rate": r0,
                                             "w": int(cfg.get("vid_w") or 0)}).encode("utf-8"))
            iq = queue.Queue()                             # 받은 것 (TCP 는 읽는 일꾼이, UDP 는 VURecv 가 넣는다)
            if cfg.get("udp_vid", True):                   # UDP 화면 (파섹처럼) — 게임 PC 와 직접 길이 있으면
                with lock:
                    aip = next((x.get("addr") for x in st["agents"] if x["id"] == aid), "") or ""
                if aip.startswith("100."):
                    try:
                        vr = VURecv(aip, secrets.token_bytes(8), lambda fb: iq.put((T_VID, fb, time.perf_counter())))
                        send_msg(s, T_VID, json.dumps({"fps": r0, "udp": {"ip": vr.ip, "port": vr.port,
                                                                          "tok": vr.tok.hex()}}).encode("utf-8"))
                        stm["vr"] = vr
                    except Exception as e:
                        log("UDP 화면 준비 실패", repr(e)[:120])
                        vr = None
            stm["wl"] = threading.Lock()
            stm["sock"] = s
            if not stm["alive"]:
                return
            vid_rate(stm, stm["rate"])                     # 붙는 사이에 보기 ↔ 미리 받기가 바뀌었을 수도 · 보낸 때 표시·화질 단계도 알린다
            s.settimeout(30)
            ctx = None
            if cfg.get("hw_dec", True):                    # 그래픽카드로 풀기 — 약한 PC 의 CPU 를 아낀다 (12-15 실측: CPU 3.8 → 0.9ms/장, 늦게 나오는 장 0)
                for hw_ in ("dxva2", "d3d11va"):
                    try:
                        from av.codec.hwaccel import HWAccel
                        ctx = av.CodecContext.create("h264", "r", hwaccel=HWAccel(device_type=hw_, allow_software_fallback=True))
                        stm["hw"] = hw_
                        break
                    except Exception:
                        ctx = None
            if ctx is None:
                ctx = av.CodecContext.create("h264", "r")
                ctx.thread_type = "SLICE"                  # 장 단위 여러 일꾼은 몇 장씩 늦게 나와서 안 씀
            try:
                ctx.flags |= int(av.codec.context.Flags.low_delay)
            except Exception:
                pass
            last_draw = 0.0

            def rd():                                      # TCP 읽는 일꾼 — UDP 약속(칸 번호·시작 표시)은 여기서 처리, 나머지는 줄에
                try:
                    while stm["alive"]:
                        typ_, body_ = recv_msg(s)
                        if vr and typ_ == T_VINFO and b'"udp' in body_:
                            inf_ = json.loads(body_.decode("utf-8"))
                            if "udp" in inf_:
                                vr.peer(inf_["udp"]["port"])
                            elif "udp_on" in inf_:
                                vr.start_at(inf_["udp_on"])   # 이 앞 TCP 장들은 이미 줄에 들어갔다 — 순서가 안 섞인다
                                log("UDP 화면 켜짐", aid)
                            continue
                        iq.put((typ_, body_, time.perf_counter()))
                except Exception as e:
                    iq.put(("err", e))
            threading.Thread(target=rd, daemon=True).start()
            while stm["alive"]:
                try:
                    it = iq.get(timeout=35)
                except queue.Empty:
                    raise TimeoutError("35초 동안 아무것도 안 옴")
                if it[0] == "err":
                    raise it[1]
                typ, body, ta = it                         # ta = 받은 일꾼이 줄에 넣은 때 (멈춤이 길 탓인지 여기 탓인지 가르려고, 12-14)
                now = time.time()
                bad = False
                if vr and vr.next is not None and not stm.get("udp_off") and now - stm.get("lt5", 0) >= 5:   # 5초에 장을 3번 넘게 버리면 이 길은 UDP 가 더 나쁨
                    bad = vr.st["lost"] - stm.get("lost5", 0) >= 3
                    stm["lt5"], stm["lost5"] = now, vr.st["lost"]
                if vr and vr.next is not None and (now - vr.last_rx > 4 or bad) and not stm.get("udp_off"):   # UDP 가 끊김 — TCP 로 돌아간다
                    stm["udp_off"] = True
                    vr.dead = True
                    log("UDP 화면 끊김 — TCP 로", vr.st)
                    try:
                        with stm["wl"]:
                            send_msg(s, T_VID, json.dumps({"fps": stm["rate"], "udp_off": 1}).encode("utf-8"))
                    except Exception:
                        pass
                shown = vid["show"] is stm
                if shown and not stm.get("shown_t"):       # 1:1 로 보이기 시작한 때 — 여는 순간 잠깐 쌓이는 장으로 '밀린 장 버리기'를 하지 않게 (12-23)
                    stm["shown_t"] = time.time()
                elif not shown:
                    stm["shown_t"] = 0.0
                if shown:                                  # 1:1 창 위에 보여 줄 연결 경로 (12-21)
                    vid["route"] = "UDP 직통" if (vr and vr.next is not None and not stm.get("udp_off")) else "중계 TCP"
                sm = None
                if shown:                                  # 보는 동안만 잰다 (미리 받다 넘어오면 vid_start 가 새로 만든다)
                    sm = stm.get("sum")
                    if sm is None:
                        sm = stm["sum"] = {"aid": aid, "t0": now, "pk": 0, "fr": 0, "gap": 0.0, "b": 0, "lt": 0.0, "g200": 0}
                if typ == T_VINFO:
                    inf = json.loads(body.decode("utf-8"))
                    if "stat" in inf:                      # 게임 PC 쪽 5초 속도 — 보는 중이면 가장 느렸던 것을 남긴다
                        if sm is not None:                 # 보는 동안 5초마다 받은 장·바이트도 같이 (버벅임이 게임 PC 탓인지 길 탓인지 가르려고, 12-14 회사)
                            pk5, b5 = sm["pk"] - sm.get("pk5", 0), sm["b"] - sm.get("b5", 0)
                            sm["pk5"], sm["b5"] = sm["pk"], sm["b"]
                            log("게임 PC 5초", inf["stat"], "· 여기 받은 장 %d (%.0f장/초) · %.1fMb/s · 가장 긴 멈춤 %.2f초" % (
                                pk5, pk5 / 5, b5 * 8 / 5 / 1e6, sm.get("gap5", 0.0)),
                                *(["· UDP 받기", vr.st] if vr and vr.next is not None and not stm.get("udp_off") else []))
                            sm["gap5"] = 0.0
                        if sm is not None and inf["stat"].get("속도", 60) >= 30:
                            sm["src"] = inf["stat"]
                            if inf["stat"].get("찍기장", 99) < sm.get("src_min", {}).get("찍기장", 99):
                                sm["src_min"] = inf["stat"]
                        continue
                    stm["info"] = inf
                    if shown:
                        vid["info"] = stm["info"]
                    log("TCP 화면 받음", stm["info"], "풀기 " + (stm.get("hw") or "CPU"), "" if shown else "(미리 받기)")
                    continue
                if typ != T_VID:
                    continue
                qn = None
                if body[-4:] == VID_TS and len(body) > 12:   # 새 게임 PC — 장 끝의 보낸 때: 받은 때와의 차이에서 '가장 빨랐던 것'을 빼면 길에서 밀린 시간
                    sts_ = struct.unpack(">Q", body[-12:-4])[0]
                    d_ = (time.time() - (time.perf_counter() - ta)) * 1000 - sts_
                    if shown and sm is not None:           # 게임 PC 가 앞 장과 몇 ms 사이를 두고 보냈나 (멈춤이 게임 PC 탓인지 길 탓인지)
                        sm["sg"] = (sts_ - sm["sts"]) / 1000 if sm.get("sts") else 0.0
                        sm["sts"] = sts_
                    body = body[:-12]
                    stm["ab_ok"] = True
                    if now - stm.get("bt", 0.0) > 30:      # 바닥값은 최근 30~60초 것만 (시계가 조금씩 어긋나도 따라가게)
                        stm["b0"], stm["b1"], stm["bt"] = stm.get("b1", d_), d_, now
                    stm["b1"] = min(stm["b1"], d_)
                    qn = max(0.0, d_ - min(stm["b0"], stm["b1"])) / 1000
                catch = stm.get("catch", 0)
                if catch:                                  # 밀린 장 따라잡는 중 — 마지막 장만 그린다 (재기에도 안 넣는다 — 따라잡는 장은 원래 늦다)
                    stm["catch"] = catch - 1
                if shown and stm.get("ab_ok") and not catch:             # 화질 자동 조절 재기
                    w8 = stm.get("w8")
                    if not w8:
                        w8 = stm["w8"] = {"t": now, "nmin": 9.0, "nmax": 0.0, "lmin": 9.0, "lmax": 0.0}
                    lw_ = time.perf_counter() - ta
                    w8["lmin"], w8["lmax"] = min(w8["lmin"], lw_), max(w8["lmax"], lw_)
                    if qn is not None:
                        w8["nmin"] = min(w8["nmin"], qn)
                        if h264_key(body):                 # 키 장(크기를 바꿀 때 등)은 원래 커서 잠깐 늦다 — '최대'에는 안 셈 (단계가 줄줄이 내려가지 않게)
                            w8["key"] = True
                        elif not w8.get("key"):
                            w8["nmax"] = max(w8["nmax"], qn)
                    if now - w8["t"] >= 1.0:
                        if w8["nmin"] > 8:
                            w8["nmin"] = 0.0
                        abr_eval(stm, w8, iq)
                        w8.update(t=now, nmin=9.0, nmax=0.0, lmin=9.0, lmax=0.0, key=False, dsum=0.0, dn=0)
                if shown:                                  # 멈춤 재기는 보는 중일 때만 — 앞 장과의 간격이 가장 길었던 것 · 0.2초 넘은 횟수
                    if sm["lt"]:
                        gp = now - sm["lt"]
                        sm["gap"] = max(sm["gap"], gp)
                        sm["gap5"] = max(sm.get("gap5", 0.0), gp)
                        sm["g200"] += gp > 0.2
                    sm["lt"] = now
                    tq = time.perf_counter()               # 0.1초 넘게 멈추면 한 줄: 도착 간격(길·게임 PC) / 줄에서 기다림·풀기(이 PC)
                    if sm.get("alt"):
                        ag, dg = ta - sm["alt"], tq - sm["dqt"]
                        if (ag > 0.1 or dg > 0.1) and tq - sm.get("slog", 0.0) > 0.5:
                            sm["slog"] = tq
                            sg_ = sm.get("sg", 0.0)
                            log("1:1 멈춤: 도착 간격 %.0fms · 꺼낸 간격 %.0fms · 줄에서 기다림 %.0fms · 앞 장 풀기 %.0fms · 줄 %d개 · %s · 게임 PC 보낸 간격 %.0fms → %s" % (
                                ag * 1000, dg * 1000, (tq - ta) * 1000, sm.get("dec", 0.0) * 1000, iq.qsize(),
                                "UDP" if vr and vr.next is not None and not stm.get("udp_off") else "TCP", sg_ * 1000,
                                "이 PC 탓" if dg > 0.1 and ag <= 0.1 else "게임 PC 가 늦게 보냄(찍기·게임)" if sg_ >= ag * 0.7 else "길에서 늦음"))
                    sm["alt"], sm["dqt"] = ta, tq
                    sm["pk"] += 1
                    sm["b"] += len(body)
                    vid["bytes"] += len(body)
                t_dec = time.perf_counter()
                frames = ctx.decode(av.Packet(body))
                if sm is not None:
                    sm["dec"] = time.perf_counter() - t_dec
                    w8_ = stm.get("w8")
                    if w8_ is not None:
                        w8_["dsum"] = w8_.get("dsum", 0.0) + sm["dec"]
                        w8_["dn"] = w8_.get("dn", 0) + 1
                if not frames:
                    continue
                stm["last"] = frames[-1]
                if shown:
                    sm["fr"] += len(frames)
                if not shown or not stm["alive"]:
                    continue
                if stm.get("catch") or (now - last_draw < 0.1 and not iq.empty()):   # 밀려 있으면 그리기는 건너뛰고 따라잡는다
                    continue
                last_draw = now
                try:
                    vid_draw(frames[-1])
                except Exception as e:
                    log("TCP 화면 그리기 오류", repr(e)[:120])
        except Exception as e:
            if stm["alive"]:
                log("TCP 화면 끊김", repr(e)[:120])
        finally:
            try:
                if s:
                    s.close()
            except Exception:
                pass
            if vr:
                vr.close()
            vid_sum_log(stm)
            if vid["streams"].get(aid) is stm:
                vid["streams"].pop(aid, None)
            if vid["show"] is stm and stm["alive"]:        # 보던 화면이 끊김 — big_tick 이 사진으로 이어 보다 다시 붙인다
                vid["show"], vid["live"], vid["ended"] = None, False, time.time()
            stm["alive"] = False

    def vid_sum_log(stm=None):
        stm = stm or vid["show"]
        sm = stm.pop("sum", None) if stm else None
        if not sm or not sm["pk"]:
            return
        dt = max(0.1, sm["lt"] - sm["t0"])
        with lock:
            nm = next((x["name"] for x in st["agents"] if x["id"] == sm["aid"]), sm["aid"])
        vr = stm.get("vr") if stm else None
        log("TCP 화면 통계", nm, "%.0f초 · 받은 장 %d (%.0f장/초) · 평균 %.1fMb/s · 가장 긴 멈춤 %.2f초 · 0.2초 넘는 멈춤 %d번" % (
            dt, sm["fr"], sm["fr"] / dt, sm["b"] * 8 / dt / 1e6, sm["gap"], sm["g200"]),
            *(["· UDP", vr.st] if vr and vr.next is not None else ["· TCP"]),
            *(["· 게임 PC 마지막 5초", sm["src"], "· 가장 느린 5초", sm.get("src_min")] if sm.get("src") else []))

    inq = {"q": 0, "pd": 0, "bid": secrets.token_hex(4)}   # 조작 번호 — 게임 PC 가 두 길(직통·중계)로 온 같은 조작을 한 번만, 순서대로 누른다

    def send_input(**ev):
        if os.environ.get("MOONVIEW_TEST_GHOST"):          # 안 보이는 점검 중엔 조작을 절대 안 보냄
            return
        if ev.get("t") in ("d", "u", "r"):                 # [진단 12-15] 누르기·떼기 짝이 맞는지 — '안 눌렀는데 창을 끈다'
            log("조작 %s" % {"d": "누름", "u": "뗌", "r": "들어갈 때 단추 풀기"}[ev["t"]], ev.get("b", ""), big.get("name", ""),
                "버림(넘기는 중)" if ev["t"] == "d" and time.time() < vid.get("hold", 0.0) else "")
        if ev.get("t") in ("d", "w") and time.time() < vid.get("hold", 0.0):   # 넘기는 중 — 화면은 아직 앞 PC 라 누르기는 버림
            return
        r_ = spot["rec"]
        if r_ is not None and big["win"] and ev.get("t") == "d" and "x" in ev and not big.get("crop"):   # [자리 단추] 등록 중 — 누른 자리 기억
            spot_rec_add(r_, float(ev["x"]), float(ev["y"]), int(ev.get("b") or 1), time.time())
            root.after(0, spot_paint)
        s = st["sock"]
        if big["win"] and big["ctl"]:                      # 중계가 끊겨도 직통 길로는 간다
            ev["id"] = big["aid"]
            ev["ts"] = int(time.time() * 1000)                 # 게임 PC 가 조작이 얼마나 밀려 처리되는지 잰다 (12-15)
            if ev.get("t") in ("d", "u", "w", "r", "k", "m"):
                inq["q"] += 1
                ev.update(q=inq["q"], bid=inq["bid"])
                if ev["t"] != "m":                         # 누름·뗌·키·휠은 앞 것 번호를 달아 순서를 지키게
                    ev["pd"], inq["pd"] = inq["pd"], inq["q"]
                stm_ = vid["streams"].get(big["aid"])
                vr_ = stm_.get("vr") if stm_ else None
                if vr_ and vr_.got and not vr_.dead:       # 화면이 오는 직통 길로 먼저 (중계를 안 거침, 12-17)
                    try:
                        vr_.send_inp(json.dumps(ev).encode("utf-8"))
                    except Exception:
                        pass
            try:
                if s:
                    with slock:
                        send_msg(s, T_INPUT, json.dumps(ev).encode("utf-8"))
            except Exception:
                pass

    def release_all():
        """창을 떠나거나 닫을 때 누르고 있던 키·버튼을 떼 준다 (상대 PC 에서 눌린 채로 남지 않게)."""
        if not big["win"]:
            return
        for vk in list(big["keys"]):
            send_input(t="k", v=vk, d=0)
        for b in list(big["btns"]):
            send_input(t="u", b=b)
        big["keys"].clear()
        big["btns"].clear()

    clipst = {"aid": None, "seq": -1, "lk": threading.Lock()}

    def clip_sync():
        """내 클립보드 → 지금 1:1 로 조작하는 PC. 클립보드가 바뀌거나 F7·F8 로 다른 PC 로 넘기면 넣어 준다
        — 한 PC 에서 복사하고 옆 PC 로 넘겨 바로 붙여넣게 (12-15 사용자: Ctrl+C·Ctrl+V 가 PC 사이에 안 됨)."""
        if not (big["win"] and big.get("ctl") and big.get("aid") and st["sock"]):
            return
        import ctypes
        seq = ctypes.windll.user32.GetClipboardSequenceNumber()
        with clipst["lk"]:
            if (big["aid"], seq) == (clipst["aid"], clipst["seq"]):
                return
            clipst["aid"], clipst["seq"] = big["aid"], seq
            txt = clip_get()
            if txt and len(txt) <= CLIP_MAX:
                send_input(t="clip", s=txt)

    def clip_loop():
        while True:
            time.sleep(0.25)
            try:
                clip_sync()
            except Exception:
                pass
    threading.Thread(target=clip_loop, daemon=True).start()

    def big_unlayer(win):
        """다 보였으면 '투명 처리 창'(LAYERED) 표시를 뗀다 — Tk 는 -alpha 1.0 이어도 남겨 두어
        그릴 때마다 한 번 더 복사·맨 위 띠와 겹침 순서가 흔들렸다 (12-13 사장님 큰 창 0x80000 확인)."""
        if os.environ.get("MOONVIEW_TEST_GHOST"):
            return
        try:
            import ctypes
            win.attributes("-alpha", 1.0)
            u_ = __import__("ctypes").windll.user32
            h_ = int(win.wm_frame(), 16)
            u_.SetWindowLongW(h_, -20, u_.GetWindowLongW(h_, -20) & ~0x00080000)
            u_.RedrawWindow(h_, None, None, 0x1 | 0x4 | 0x80 | 0x400)
        except Exception:
            pass

    def last_to_tile():
        """큰 창에서 마지막으로 본 화면을 그 PC 칸에 바로 — 작은 그림이 늦게 바뀌어 '봤나 안 봤나' 헷갈리지 않게."""
        stm = vid.get("show")                              # 지금 보던 TCP 화면의 마지막으로 푼 장
        aid = big.get("aid")
        if not stm or stm.get("aid") != aid or not stm.get("last"):
            return
        try:
            fr = stm["last"]
            w = 640
            h = max(2, int(w * fr.height / fr.width)) // 2 * 2
            im = fr.reformat(width=w, height=h, format="rgb24").to_image()
            b = io.BytesIO()
            im.save(b, "JPEG", quality=80)
            with lock:
                st["thumbs"][aid] = b.getvalue()
                st["dirty"].add(aid)
        except Exception as e:
            log("마지막 화면 칸에 넣기 실패", repr(e)[:120])

    def big_close():
        release_all()
        last_to_tile()
        vid_stop()
        if big["win"]:
            try:                                           # 내가 옮겨 둔 자리·크기를 기억 — 다음에도 거기에 뜬다
                w = big["win"]
                zoomed = w.state() == "zoomed"
                if zoomed:
                    w.state("normal")
                cfg["big_geo"] = [w.geometry(), zoomed]
                cfg["last_aid"] = big.get("aid") or cfg.get("last_aid")   # [1:1 화면 복구] 가 다시 열 PC (바둑판을 다시 켜도 기억)
                save_cfg_items({"big_geo": cfg["big_geo"], "last_aid": cfg["last_aid"]})
            except Exception:
                pass
            try:                                           # 없애지 않고 숨겨 둔다 — 다음에 다른 PC 를 열 때 이 창을 다시 써서 F7·F8 처럼 바로 (12-13 사용자 요청)
                big["win"].withdraw()
                big["spare"] = big["win"]
            except Exception:
                try:
                    big["win"].destroy()
                except Exception:
                    pass
        big["win"] = None
        send_focus(None)

    def on_screen(geo):
        """그 자리가 지금 켜져 있는 모니터 안인지 (모니터를 빼서 화면 밖으로 사라지지 않게)."""
        import re, ctypes
        from ctypes import wintypes
        m = re.match(r"(\d+)x(\d+)([+-]-?\d+)([+-]-?\d+)", str(geo))
        if not m:
            return False
        w, h, x, y = (int(v.replace("+", "")) for v in m.groups())
        pt = wintypes.POINT(x + w // 2, y + 15)
        return bool(ctypes.windll.user32.MonitorFromPoint(pt, 0))   # MONITOR_DEFAULTTONULL

    def big_caption(a):
        me = a.get("addr") and a["addr"] == warm["mine"] or a["id"].upper() == socket.gethostname().upper()
        if me:                                             # 지금 이 PC 자신 — 조작하면 마우스가 제멋대로 움직인다
            return False, "%s — 지금 쓰고 있는 이 PC 자신이라 보기만 됩니다" % a["name"], "#ff8080"
        if not a.get("ver"):                               # 옛 버전 수신 — 조작을 못 받는다
            return False, "%s — 이 PC 는 옛 버전이라 조작이 안 됩니다 (그 PC 에서 업데이트 한 줄 실행)" % a["name"], "#ff8080"
        return True, "%s — 바로 조작할 수 있습니다 (창 제목줄을 두 번 누르면 더 크게)" % a["name"], "#ffd34d"

    def olog(*a):
        """[진단 12-14] 열기·넘기기 뒤 3초 동안 무엇을 어떤 크기로 그렸나 — '줄었다가 쫙 펴진다' 원인 찾기."""
        t0 = big.get("olog_t") or 0
        if time.time() - t0 < 3:
            log("열기 그림 +%.2f초" % (time.time() - t0), *a)

    def big_switch(a):
        """열려 있는 큰 창에서 다른 PC 로 바로 넘어간다 — 창을 새로 만들지 않아 끌어오는 느낌이 없다."""
        big["olog_t"] = time.time()
        release_all()
        last_to_tile()
        ctl, txt, fg = big_caption(a)
        big["win"].title(txt if not ctl else "%s — MoonView" % a["name"])   # 윗줄이 없으니 안내는 제목줄에
        big["cap"].configure(text=txt, fg=fg)
        zb = big["zbtn"]
        zb.configure(text="🔍 클라 하나만", bg="#1f6feb")
        if ctl and not zb.winfo_ismapped():
            zb.pack(side="right", padx=4, pady=2, before=big["stat"])
        elif not ctl:
            zb.pack_forget()
        with lock:
            first = st["thumbs"].get(a["id"])              # 큰 화면이 오기 전엔 작은 그림이라도 즉시
            st["big"] = None
        big["lbl"].configure(cursor="")
        big.update(aid=a["id"], name=a["name"], pid=None, seen=0.0, got_big=False, last_th=first, ctl=ctl,
                   crop=False, txt=txt, last_im=None, drawn=None, req=0, vid_on=False, vid_retry=0.0)
        if ctl:                                            # 들어갈 때 그 PC 마우스 단추가 눌린 채면 떼 준다 — 마우스만 움직여도 창을 끌었다 (12-15 사용자)
            send_input(t="r")
        vid["hold"] = 0.0
        if vid["live"] and vid_ok(a) and gpu_ok():         # 넘길 때 흐린 작은 그림(480x270)을 늘려 보이지 않고, 선명한 새 화면이 올 때까지 보던 화면 그대로 (12-15 사용자)
            vid["hold"] = time.time() + 1.5
            aid_ = a["id"]
            root.after(1550, lambda: big.get("aid") == aid_ and not vid["live"] and paint(True))   # 1.5초 안에 안 오면 그때 작은 그림
        if vid_ok(a):
            vid_start(a)                                   # 미리 받아 둔 앞·뒤 PC 면 바로 선명하게
        else:
            vid_stop()
        if first:
            big_show(first)
        want_size(now=True)
        big["lbl"].focus_force()

    def wait_vid():
        """큰 창을 보이기 전에 TCP 화면 첫 장을 기다려야 하나 (TCP 로 보는 PC · 그래픽카드로 그림 · 아직 첫 장 전)."""
        if vid["live"] or not big["win"] or not gpu_ok():
            return False
        with lock:
            a = next((x for x in st["agents"] if x["id"] == big.get("aid")), None)
        return bool(a and vid_ok(a))

    def btn_held(b):
        try:
            u_ = __import__("ctypes").windll.user32
            sw = bool(u_.GetSystemMetrics(23))
            vk = {1: 0x02 if sw else 0x01, 2: 0x04, 3: 0x01 if sw else 0x02}.get(b)
            return bool(vk and u_.GetAsyncKeyState(vk) & 0x8000)
        except Exception:
            return False

    def big_open(a):
        big["olog_t"] = time.time()
        big["open_t"] = time.time()                        # 여는 클릭이 새 화면으로 따라 들어가지 않게 (on_down)
        big["phys"] = set()                                # 창을 연 뒤 손으로 실제로 누른 단추 (12-21 2.18: 2.15 의 시각 비교가 안 맞아 여는 클릭이 게임 PC 로 23번 샜다)
        big["phys_tok"] = tok_ = big.get("phys_tok", 0) + 1

        def phys_watch():                                  # 바둑판(Tk)이 바빠도 놓치지 않게 따로 돈다 — 5ms 마다 실제 마우스 단추를 본다
            import ctypes
            u_ = __import__("ctypes").windll.user32
            sw = bool(u_.GetSystemMetrics(23))
            vks = {1: 0x02 if sw else 0x01, 2: 0x04, 3: 0x01 if sw else 0x02}
            was = {b: (b in big["held_open"]) for b in vks}   # 연 순간 눌려 있던 건 '새로 누름' 이 아님
            t_end = time.time() + 2.5
            while time.time() < t_end and big.get("phys_tok") == tok_:
                for b, v in vks.items():
                    d = bool(u_.GetAsyncKeyState(v) & 0x8000)
                    if d and not was[b]:
                        big["phys"].add(b)
                    was[b] = d
                time.sleep(0.005)
        big["held_open"] = {b for b in (1, 2, 3) if btn_held(b)}
        threading.Thread(target=phys_watch, daemon=True).start()
        if big["win"] and big["aid"] == a["id"]:           # 이미 열려 있으면 앞으로만
            big["win"].deiconify()
            big["win"].lift()
            big["lbl"].focus_force()
            return
        if big["win"]:                                     # 다른 PC 로 — 창은 그대로, 내용만 바로 바꾼다 (리모트티처럼)
            big_switch(a)
            return
        sp, big["spare"] = big.get("spare"), None
        try:
            sp = sp if sp is not None and sp.winfo_exists() else None
        except Exception:
            sp = None
        if sp is not None:                                 # 닫을 때 숨겨 둔 큰 창을 다시 쓴다 — 새로 만들지 않아 바로 뜬다
            big["win"] = sp
            try:                                           # 다 갖출 때까지 투명 — 숨겼다 다시 보이면 Tk 가 옛 크기(2048x1152)로 먼저 띄웠다가
                sp.attributes("-alpha", 0.0)               # 모니터 전체로 늘려 '줄었다가 쫙 펴지는' 느낌이었다 (12-15 기록: +0.07초에 2048x1152 → 2560x1440)
            except Exception:
                pass
            big_switch(a)
            big_full(sp, True)                             # 열 때는 언제나 모니터 전체 (12-12 사용자 지시)
            sp.deiconify()
            big_full(sp, True)                             # 보인 다음 한 번 더 — Tk 가 기억하던 크기로 되돌린 것을 덮는다
            try:
                sp.update_idletasks()
                sp.update()
            except Exception:
                pass
            paint(True)

            def show_sp(n=0):
                if big["win"] is not sp:
                    return
                if wait_vid() and n < 30:                  # TCP 화면 첫 장까지 투명 (최대 1.5초)
                    root.after(50, lambda: show_sp(n + 1))
                    return
                try:
                    sp.attributes("-alpha", 0.0 if os.environ.get("MOONVIEW_TEST_GHOST") else 1.0)
                except Exception:
                    pass
                sp.lift()
                big_unlayer(sp)
                olog("보임", "TCP" if vid["live"] else "사진")
            show_sp()
            try:
                MoonKeys.force_front(int(sp.wm_frame(), 16))
            except Exception:
                pass
            if not os.environ.get("MOONVIEW_TEST_GHOST"):
                big["lbl"].focus_force()
            log("열기 — 숨겨 둔 큰 창을 다시 씀", a["name"])
            return
        big_close()
        W, H = (int(x) for x in stream_size().lower().split("x"))
        # 바둑판이 있는 모니터 한가운데에 (모니터가 둘이어도 메인 모니터로 튀지 않게)
        rx, ry, rw, rh = root.winfo_rootx(), root.winfo_rooty(), root.winfo_width(), root.winfo_height()
        W, H = min(W, rw - 20), min(H, rh - 90)
        win = tk.Toplevel(root, bg="#000")
        try:                                               # 그림이 그려질 때까지 투명 — 안 그러면 검은 창이 먼저 번쩍했다가 바둑판이 비쳤다가 그림이 나온다 (12-12 녹화로 확인)
            win.attributes("-alpha", 0.0)
        except Exception:
            pass
        win.title("%s — MoonView" % a["name"])
        fp = moon_front()[0]                               # 고화질에서 넘어왔으면 그 창의 최신 자리부터
        if fp and fp in opened.values():
            moon_rect(MoonKeys.stream_window(fp))
        geo = cfg.get("big_geo")
        lm, dl = moon_geo.get("last"), moon_geo.get("delta")
        if lm:                                             # 고화질(Moonlight)을 보던 자리·크기 그대로 — 넘어가도 단추·그림 자리가 안 바뀐다
            b = moon_geo.get("b") or (0, 0, 0, 0)          # 큰 창 그림 칸 = Moonlight 창에서 테두리를 뺀 크기 (그래야 겹칠 때 크기가 안 바뀜)
            dl = dl or (0, 0, -(b[0] + b[2]), -(b[1] + b[3]))   # 차이를 아직 못 쟀어도 (큰 창을 최대화해 두면 못 잼) 보던 모니터로 — 예전엔 지난 큰 창 자리(다른 모니터)로 떴다
            g = "%dx%d+%d+%d" % (lm[2] + dl[2], lm[3] + dl[3], lm[0] + dl[0], lm[1] + dl[1])   # '+-2567' 꼴 — '%+d' 는 '-2567' 이 되어 Tk 가 '오른쪽 끝에서'로 읽어 다른 모니터로 갔다
            if on_screen(g):
                geo = [g, False]
        big["full"] = False
        tgt = None
        # 12-12 사용자: "PC 하나 누르면 화면 전체로, 작업 표시줄까지 다 차지" — 언제나 그 모니터 전체 (테두리·제목줄 없이)
        cx, cy = rx + rw // 2, ry + rh // 2                # 모니터 = 지난번 큰 창이 있던 모니터, 없으면 바둑판이 있는 모니터
        if geo and on_screen(geo[0]):
            try:
                import re
                gw, gh, gx, gy = (int(v) for v in re.match(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", geo[0]).groups())
                cx, cy = gx + gw // 2, gy + gh // 2
            except Exception:
                pass
        tgt = mon_rect_at(cx, cy)                          # 화면 밖에서 모양과 첫 그림을 다 갖춘 뒤 한 번에 제자리로 (제자리에서 만들면 번쩍였다)
        if tgt:
            win.geometry("%dx%d+%d+%d" % (tgt[2], tgt[3], -20000, -20000))
        else:
            win.geometry("%dx%d+%d+%d" % (W, H, rx + (rw - W) // 2, ry + max(0, (rh - H) // 2 - 20)))
            big_full(win, True)
        win.protocol("WM_DELETE_WINDOW", big_close)
        try:
            win.update_idletasks()
            MoonKeys.no_anim(int(win.wm_frame(), 16))
        except Exception:
            pass
        if tgt:
            big_full(win, True, mr=tgt, park=True)         # 화면 밖에서 테두리 떼고 모니터 크기로
        top = tk.Frame(win, bg="#2b2d31")                  # 이름·단추 줄은 안 보인다 (같은 단추가 떠 있는 띠에 있음) — 화면을 넓게
        ctl, txt, fg = big_caption(a)
        if not ctl:
            win.title(txt)                                 # 윗줄이 없으니 '조작 안 됨' 안내는 제목줄에
        cap = tk.Label(top, bg="#2b2d31", fg=fg, font=("맑은 고딕", 10, "bold"), anchor="w", padx=8, text=txt)
        cap.pack(side="left", fill="x", expand=True)
        tk.Button(top, text="✕ 닫기", font=("맑은 고딕", 10), bg="#3a3d44", fg="#fff", relief="flat",
                  command=big_close).pack(side="right", padx=4, pady=2)
        zbtn = tk.Button(top, text="🔍 클라 하나만", font=("맑은 고딕", 10, "bold"), bg="#1f6feb", fg="#fff",
                         relief="flat", command=lambda: toggle_crop())
        if ctl:
            zbtn.pack(side="right", padx=4, pady=2)
        stat = tk.Label(top, bg="#2b2d31", fg="#8b949e", font=("맑은 고딕", 9), padx=6)
        stat.pack(side="right")
        lbl = tk.Frame(win, bg="#000", bd=0, takefocus=1)     # 그림은 윈도우가 이 칸에 직접 그린다 (빠름)
        lbl.pack(fill="both", expand=True)
        with lock:
            first = st["thumbs"].get(a["id"])              # 큰 화면이 오기 전엔 작은 그림이라도 즉시
            st["big"] = None
        big.update(win=win, lbl=lbl, cap=cap, aid=a["id"], name=a["name"], pid=None, seen=0.0, W=W, H=H,
                   photo=None, got_big=False, last_th=first, disp=(0, 0, 1, 1), ar=16 / 9, req=0,
                   req_job=None, mv=0.0, keys=set(), btns=set(), chk=0.0, ctl=ctl, crop=False,
                   zbtn=zbtn, txt=txt, stat=stat, hwnd=lbl.winfo_id(), last_im=None, drawn=None,
                   n_draw=0, n_t=time.time(), vid_on=False, vid_retry=0.0)
        try:                                               # 이 창은 '원격 화면' 표시 — 집 PC 런처가 F11 등 단축키를 여기서 누른 건 게임 PC 몫으로 보고 자기는 안 한다
            import ctypes
            u_ = ctypes.WinDLL("user32")
            u_.GetAncestor.restype, u_.GetAncestor.argtypes = ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_uint]
            u_.SetPropW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_void_p]
            u_.SetPropW(u_.GetAncestor(big["hwnd"], 2), "MoonViewRemote", 1)
        except Exception:
            pass
        if vid_ok(a):
            vid_start(a)

        def pos(e, clamp=False):
            ox, oy, dw, dh = big["disp"]
            x, y = (e.x - ox) / dw, (e.y - oy) / dh
            if not (0 <= x <= 1 and 0 <= y <= 1):
                if not clamp:
                    return None
                x, y = min(1.0, max(0.0, x)), min(1.0, max(0.0, y))
            return round(x, 5), round(y, 5)

        def btn_sync(poll=False):
            """보낸 '누름'의 '뗌'이 빠졌는지 — 손의 실제 단추가 떼어져 있으면 그 PC 에도 뗌을 보낸다.
            1:1 이 열리는 순간 그리기 창이 뜨면서 뗌이 이 창으로 안 와, 그 PC 에서 단추가 20초 눌린 채
            마우스만 움직여도 게임 창이 끌려 다녔다 (12-15 07:38 기록: 누름 → 20초 뒤 뗌)."""
            if not big["btns"] or big["win"] is not win:
                return
            try:
                u_ = ctypes.windll.user32
                sw = bool(u_.GetSystemMetrics(23))         # 왼손잡이 설정(단추 바꿈) — GetAsyncKeyState 는 실제 단추 기준
                for b in list(big["btns"]):
                    vk = {1: 0x02 if sw else 0x01, 2: 0x04, 3: 0x01 if sw else 0x02}.get(b)
                    if vk and not (u_.GetAsyncKeyState(vk) & 0x8000):
                        big["btns"].discard(b)
                        log("조작 뗌 놓침 — 손은 뗐는데 그 PC 는 눌린 채라 뗌 보냄", b, big.get("name", ""))
                        send_input(t="u", b=b)
            except Exception:
                pass
            if poll and big["btns"]:
                root.after(100, lambda: btn_sync(True))

        def on_move(e):
            btn_sync()
            now = time.time()
            if now - big["mv"] < 0.008:                    # 1초에 125번까지 (30번이면 마우스가 뚝뚝 끊겨 따라왔다)
                return
            p = pos(e)
            if p:
                big["mv"] = now
                send_input(t="m", x=p[0], y=p[1])

        def on_down(e):
            lbl.focus_set()
            p = pos(e)
            dt = time.time() - big.get("open_t", 0.0)
            if p and e.num in BTN and dt < 2.5 and e.num not in big.get("phys", ()) and not (btn_held(e.num) and e.num not in big.get("held_open", ())):   # 연 뒤 2.5초 안: 창을 연 뒤 손으로 실제로 누른 게 확인된 것(또는 지금 누르고 있는 것)만 보낸다
                log("조작 누름 버림 — 창을 연 뒤 실제로 누른 적 없음(여는 클릭이 따라옴)", e.num, big.get("name", ""), "%.2f초" % dt)   # 12-20 막음 → 2.15 에 풀려 23번 샘 → 2.18 다시 막음
                return
            if p and e.num in BTN:
                big["btns"].add(e.num)
                send_input(t="d", b=e.num, x=p[0], y=p[1])
                root.after(150, lambda: btn_sync(True))   # 움직이지 않아도 뗌 놓침을 0.1초마다 확인

        def on_up(e):
            if e.num in big["btns"]:
                big["btns"].discard(e.num)
                p = pos(e, True)
                send_input(t="u", b=e.num, x=p[0], y=p[1])

        def on_key(e, down):
            if e.keycode in hot_held:                      # 단축키로 쓴 키를 뗄 때 — 그 PC 로 안 보낸다
                if not down:
                    hot_held.discard(e.keycode)
                return "break"
            if down and not cfg.get("hotkeys_off") and e.keycode not in MOD_KEYS:
                acts = hk_find(hk, e.keycode, cur_mods())
                if acts:                                   # [환경 설정] 단축키 — 그 PC 로 안 보내고 여기서 처리
                    hot_held.add(e.keycode)
                    root.after(0, lambda: hot(acts, "big", True))
                    return "break"
            vk = e.keycode & 0xFF
            if down and ((vk == 0x56 and cur_mods() & 1) or (vk == 0x2D and cur_mods() & 2)):   # Ctrl+V·Shift+Insert — 붙이기 전에 내 클립보드부터
                clip_sync()
            if vk:
                (big["keys"].add if down else big["keys"].discard)(vk)
                send_input(t="k", v=vk, d=1 if down else 0)
            return "break"                                 # 이 창에서는 키를 쓰지 않고 그 PC 로만

        def on_size(e):
            if (e.width, e.height) != (big["W"], big["H"]) and e.width > 20 and e.height > 20:
                olog("창 크기 바뀜", "%dx%d → %dx%d" % (big["W"], big["H"], e.width, e.height))
                big["W"], big["H"] = e.width, e.height
                want_size()
                paint(True)
                tb["t"] = 0.0                              # 창 크기를 바꾸는 동안에도 띠가 바로 따라오게 (끄는 동안 띠가 엉뚱한 데 남아 사라진 것처럼 보였다)
                tb_tick()

        for ev in ("<Motion>", "<B1-Motion>", "<B2-Motion>", "<B3-Motion>"):
            lbl.bind(ev, on_move)
        lbl.bind("<ButtonPress>", on_down)
        lbl.bind("<ButtonRelease>", on_up)
        lbl.bind("<MouseWheel>", lambda e: send_input(t="w", d=e.delta))
        lbl.bind("<Configure>", on_size)
        lbl.bind("<Expose>", lambda e: paint(True))
        win.bind("<KeyPress>", lambda e: on_key(e, True))
        win.bind("<KeyRelease>", lambda e: on_key(e, False))
        win.bind("<FocusOut>", lambda e: release_all() if e.widget is win or e.widget is lbl else None)
        no_ime(win)
        if first:
            big_show(first)
        lbl.focus_force()
        want_size(now=True)

        def reveal(n=0):                                   # 자리·크기가 잡히고 그림이 한 번 그려진 다음에 보이게
            if big["win"] is not win:
                return
            try:
                win.update_idletasks()
                if big.get("last_im") is None and n < 6:   # 그림이 아직 없으면 조금 더 (최대 0.3초)
                    root.after(50, lambda: reveal(n + 1))
                    return
                if wait_vid() and n < 30:                  # TCP 화면 첫 장까지 (최대 1.5초) — 작은 사진이 다른 크기로 먼저 보였다가 바뀌어 '줄었다 펴지는' 느낌 (12-15 녹화)
                    root.after(50, lambda: reveal(n + 1))
                    return
                if tgt:                                    # 화면 밖에서 다 갖췄으니 이제 제자리로 (아직 투명)
                    import ctypes
                    ctypes.windll.user32.SetWindowPos(int(win.wm_frame(), 16), 0, tgt[0], tgt[1], tgt[2], tgt[3], 0x0004 | 0x0010)
                    win.update_idletasks()
                    win.update()                           # 옮긴 자리에서 칸이 다시 그려지는 걸(검은 바탕) 투명할 때 끝내 둔다
                paint(True)
                win.attributes("-alpha", 0.0 if os.environ.get("MOONVIEW_TEST_GHOST") else 1.0)   # 점검 중엔 안 보이게
                olog("보임", "TCP" if vid["live"] else "사진")
                big_unlayer(win)
                if tgt:
                    lbl.focus_force()
            except Exception:
                pass
        root.after(40, reveal)

    def toggle_crop():
        """클라 하나만 크게·빠르게 ↔ 화면 전체. 고르는 클라 = 그 PC 에서 마우스가 마지막으로 있던 클라."""
        if not big["win"]:
            return
        big["crop"] = not big["crop"]
        big["olog_t"] = time.time()
        olog("클라 하나만" if big["crop"] else "전체 화면으로")
        release_all()
        if big["crop"]:
            big["zbtn"].configure(text="🖥 전체 화면", bg="#3a3d44")
            big["cap"].configure(text="%s — 클라 하나만 (마우스가 있던 클라 · 다른 클라는 [전체 화면] → 그 클라에 "
                                      "마우스 → 다시 [클라 하나만])" % big["name"])
        else:
            big["zbtn"].configure(text="🔍 클라 하나만", bg="#1f6feb")
            big["cap"].configure(text=big["txt"])
        big["req"] = 0
        # 12-15 사용자 '확대하면 넓어졌다 줄어들고, 줄이면 줄었다 늘어난다' — 바뀌는 동안 옛 사진·온 화면 사진이 한 번씩 끼어 보였다.
        # 이제 바뀌는 동안은 지금 화면을 그대로 두고, 새 모양의 첫 장이 오면 그때 한 번에 바꾼다.
        stm = vid.get("show")
        fr = stm and stm.get("last")
        if big["crop"]:                                    # 클라 하나만은 예전 사진 방식으로 (TCP 화면은 화면 전체)
            big["full_ar"] = (fr.width / fr.height) if fr is not None else 16 / 9
            big["last_im"] = None                          # 옛 사진(열 때의 작은 그림 등)이 끼지 않게
            if vid["live"] and gpu_ok():
                vid["hold"] = time.time() + 1.5            # 클라 하나 첫 장이 올 때까지 TCP 화면 그대로
                root.after(1550, lambda: paint(True))
            vid_stop()
            big["vid_on"], big["vid_retry"] = False, 0.0
            want_size(now=True)
        else:
            big["vid_retry"] = time.time()                 # 전체로 돌아오면 TCP 화면 다시
            with lock:
                a_ = next((x for x in st["agents"] if x["id"] == big["aid"]), None)
            if a_ and vid_ok(a_) and gpu_ok():             # TCP 화면 첫 장이 올 때까지 클라 하나 사진 그대로 (온 화면 사진을 거치지 않음)
                big["crop_off"] = time.time() + 2.0
                send_focus(big["aid"], 0)
                def fb():                                  # 2초 안에 TCP 화면이 안 오면 사진으로
                    big["crop_off"] = 0.0
                    if big["win"] and not vid["live"] and not big["crop"]:
                        want_size(now=True)
                root.after(2050, fb)
            else:
                want_size(now=True)

    def want_size(now=False):
        """창 크기에 딱 맞는 폭으로 보내 달라고 한다 (보는 쪽에서 다시 줄이지 않아도 되게)."""
        if not big["win"] or big.get("vid_on") or vid["live"]:   # TCP 화면 중엔 사진을 안 받는다
            return
        if big["req_job"]:
            root.after_cancel(big["req_job"])
            big["req_job"] = None
        w = int(min(big["W"], big["H"] * big["ar"]))
        if abs(w - big["req"]) < 8:
            return
        if now:
            big["req"] = w
            send_focus(big["aid"], w)
        else:
            big["req_job"] = root.after(250, lambda: want_size(now=True))

    def gdi_draw(hwnd, im, ox, oy, dw, dh, clear):
        """그림을 윈도우가 창에 바로 그린다 (Tk 그림판을 거치지 않아 한 장에 수 ms)."""
        import ctypes
        from ctypes import wintypes
        u, g = ctypes.windll.user32, ctypes.windll.gdi32
        vp = ctypes.c_void_p
        u.GetDC.restype, u.GetDC.argtypes = vp, [vp]
        u.ReleaseDC.argtypes = [vp, vp]
        g.SetStretchBltMode.argtypes = [vp, ctypes.c_int]
        g.SetBrushOrgEx.argtypes = [vp, ctypes.c_int, ctypes.c_int, vp]
        g.PatBlt.argtypes = [vp] + [ctypes.c_int] * 4 + [wintypes.DWORD]
        g.StretchDIBits.argtypes = [vp] + [ctypes.c_int] * 8 + [ctypes.c_char_p, vp, wintypes.UINT, wintypes.DWORD]

        class BIH(ctypes.Structure):
            _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                        ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                        ("biSizeImage", wintypes.DWORD), ("x", ctypes.c_long), ("y", ctypes.c_long),
                        ("used", wintypes.DWORD), ("imp", wintypes.DWORD)]

        data = im.tobytes("raw", "BGRX")
        bi = BIH(ctypes.sizeof(BIH), im.width, -im.height, 1, 32, 0, 0, 0, 0, 0, 0)
        dc = u.GetDC(hwnd)
        try:
            if clear:                                      # 크기·비율이 바뀌면 남은 테두리를 검게
                g.PatBlt(dc, 0, 0, big["W"], big["H"], 0x00000042)
            g.SetStretchBltMode(dc, 4)                     # HALFTONE — 글자가 깨지지 않게
            g.SetBrushOrgEx(dc, 0, 0, None)
            g.StretchDIBits(dc, ox, oy, dw, dh, 0, 0, im.width, im.height, data, ctypes.byref(bi), 0, 0x00CC0020)
        finally:
            u.ReleaseDC(hwnd, dc)

    def paint(clear=False):
        if vid["live"] or time.time() < vid.get("hold", 0.0):   # TCP 화면이 그리는 중 · 넘기는 중(보던 화면 유지) — 사진으로 덮지 않는다
            return
        im = big.get("last_im") if big["win"] else None
        if im is None:
            return
        r = min(big["W"] / im.width, big["H"] / im.height)
        dw, dh = max(1, int(im.width * r)), max(1, int(im.height * r))
        disp = ((big["W"] - dw) // 2, (big["H"] - dh) // 2, dw, dh)
        if disp != big["drawn"]:
            olog("사진", "%dx%d" % (im.width, im.height), "창 %dx%d" % (big["W"], big["H"]), "그린 칸", disp)
        clear = clear or disp != big["drawn"]
        big["disp"] = big["drawn"] = disp
        try:
            gdi_draw(big["hwnd"], im, disp[0], disp[1], dw, dh, clear)
        except Exception:
            pass

    def big_show(jpg):
        try:
            if time.time() < big.get("crop_off", 0.0):     # 클라 하나 → 전체: TCP 화면 첫 장까지 사진은 안 그림
                return
            im = Image.open(io.BytesIO(jpg))
            ar = im.width / im.height
            if time.time() < vid.get("hold", 0.0) and big.get("crop"):   # 전체 → 클라 하나: 아직 잘리지 않은(온 화면) 사진은 건너뛴다
                if abs(ar - big.get("full_ar", 16 / 9)) < 0.03:
                    return
                vid["hold"] = 0.0
                gpu_hide()                                 # TCP 그리기 창을 바로 치우고 이 사진을 그린다 (빈 화면 없이)
                big["drawn"] = None
            if abs(ar - big["ar"]) > 0.01:
                big["ar"] = ar
                want_size()
            if im.mode != "RGB":
                im = im.convert("RGB")
            big["last_im"] = im
            paint()
            big["n_draw"] += 1
        except Exception:
            pass

    def big_cursor(data):
        """그 PC 의 마우스 모양을 큰 창에도 — Moonlight 로 넘어가도 모양이 안 바뀌게."""
        import tempfile, zlib
        if not cfg.get("moon_cur_shape", False):          # 12-12 사용자: '크게 하지 말고 내가 쓰는 마우스 그대로' — 모양 안 바꿈
            return
        if not data:
            big["lbl"].configure(cursor="none")            # 게임이 마우스를 직접 그림 — 화면 속 마우스만
            return
        path = os.path.join(tempfile.gettempdir(), "moonview_cur_%08x.cur" % zlib.crc32(data))
        if not os.path.exists(path):
            with open(path, "wb") as fp:
                fp.write(data)
        big["lbl"].configure(cursor=("@" + path.replace("\\", "/"),))
        mcur["shape"][big["aid"]] = path                   # Moonlight 로 넘어가도 이 모양을 쓰게

    # ── Moonlight 화면의 마우스: 원격이 영상에 그려 보내는 마우스는 영상만큼 늦다 (누르는 자리와 어긋남) ──
    #    → (설정 moon_auto_cursor_keys 를 켰을 때만) Moonlight 가 맨 앞이 되면 한 번 Ctrl+Alt+Shift+C(내 마우스 바로 보이기) · N(원격 마우스 숨기기)를 누르고,
    #      내 마우스 화살표를 그 PC 의 게임 마우스 모양으로 잠시 바꿔 둔다 (Moonlight 에서 벗어나면 원래대로)
    mcur = {"shape": {}, "keys": set(), "front": {}, "on": None}

    def moon_cursor_tick():
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        if not cfg.get("moon_local_cursor", True):
            return
        p = wintypes.DWORD()
        u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(p))
        pid = p.value
        addr = next((a for a, x in opened.items() if x == pid), None)
        if not addr or not MoonKeys.stream_window(pid):
            mcur["front"].clear()
            if mcur["on"]:
                sys_cursor_restore()
                mcur["on"] = None
            return
        now = time.time()
        t0 = mcur["front"].setdefault(pid, now)
        busy = any(u.GetAsyncKeyState(b) & 0x8000 for b in (0x01, 0x02, 0x04))   # 마우스를 누르고 있으면 기다림
        # 기본은 끔 (12-20): Moonlight 가 이 조합을 단축키로 못 알아들으면 키가 그대로 원격 PC 로 넘어가 거기서 눌렸다
        if cfg.get("moon_auto_cursor_keys", False) and pid not in mcur["keys"] and now - t0 > 0.4 and not busy:   # 화면이 붙고 조금 뒤 한 번만 (다시 누르면 꺼지므로)
            mcur["keys"].add(pid)
            for key in (0x43, 0x4E):                        # C, N
                for vk in (0x11, 0x12, 0x10, key):
                    u.keybd_event(vk, 0, 0, 0)
                for vk in (key, 0x10, 0x12, 0x11):
                    u.keybd_event(vk, 0, 2, 0)
            log("Moonlight 마우스 바로 보이기", addr)
        with lock:
            ag = next((x for x in st["agents"] if x.get("addr") == addr), None)
        path = mcur["shape"].get((ag or {}).get("id")) if cfg.get("moon_cur_shape", False) else None   # 기본: 내 마우스 그대로
        if mcur["on"] and not path:
            sys_cursor_restore()
            mcur["on"] = None
        if path and mcur["on"] != path and os.path.exists(path):
            u.LoadCursorFromFileW.restype = ctypes.c_void_p
            h = u.LoadCursorFromFileW(path)
            if h and u.SetSystemCursor(ctypes.c_void_p(h), 32512):    # OCR_NORMAL (화살표)
                mcur["on"] = path

    def big_tick():
        if not big["win"]:
            return
        try:
            mini = big["win"].state() == "iconic"
        except Exception:
            mini = False
        if mini != big.get("mini", False):
            big["mini"] = mini
            if mini:                                       # 작업 표시줄로 내림 — 아무도 안 보는 화면은 받지 않는다. 게임 PC 는 보는 곳마다
                big["vid_retry"] = 0.0                     # 따로 찍고 압축해서, 집에 내려 둔 큰 창이 회사에서 보는 화면까지 끊기게 했다 (12-16)
                vid_stop()
                big["vid_on"], big["req"] = False, 0
                send_focus(big["aid"], 0)
                log("큰 창 내림 — 화면 받기 멈춤", big.get("name", ""))
            else:
                log("큰 창 다시 — 화면 받기 이어감", big.get("name", ""))
                with lock:
                    a = next((x for x in st["agents"] if x["id"] == big["aid"]), None)
                if a and a.get("online") and vid_ok(a) and not big.get("crop"):
                    vid_start(a)
                else:
                    want_size(now=True)
        if mini:
            return
        with lock:
            b, st["big"] = st["big"], None
            th = st["thumbs"].get(big["aid"])
            c, st["cur"] = st.get("cur"), None
        if c and c[0] == big["aid"]:
            try:
                big_cursor(c[1])
            except Exception as ex:
                log("마우스 모양 오류", repr(ex))
        now = time.time()
        if vid["live"] and not big.get("vid_on"):          # TCP 화면 첫 장이 그려짐 — 사진은 그만 (게임 PC 회선을 화면 혼자 쓰게)
            big["vid_on"] = True
            send_focus(big["aid"], 0)
            big["req"] = 0
            status.configure(text="%s — TCP 화면 (%s)" % (big["name"], vid["info"].get("enc", "")))
            hold[0] = now + 5
        elif big.get("vid_on") and not vid["live"]:        # TCP 화면이 끊김 — 사진으로 이어 보다가 3초 뒤 다시
            big["vid_on"], big["vid_retry"] = False, now + 3
            want_size(now=True)
        if big.get("vid_retry") and now >= big["vid_retry"] and not vid["live"] and not big.get("crop"):
            big["vid_retry"] = 0.0
            with lock:
                a = next((x for x in st["agents"] if x["id"] == big["aid"]), None)
            if a and a.get("online") and vid_ok(a):
                vid_start(a)
        if vid["live"]:
            pass
        elif b and b[0] == big["aid"]:
            big["got_big"] = True
            big_show(b[1])
        elif th and th is not big.get("last_th") and not big.get("got_big"):
            big["last_th"] = th                            # 옛 수신 PC (큰 화면 못 보냄) — 작은 그림으로라도
            big_show(th)
        if time.time() - big["n_t"] >= 1:                  # 1초에 몇 장 그렸는지 큰 창 위에 보여 준다
            dt = time.time() - big["n_t"]
            if vid["live"]:
                rs = vid.get("res")                        # 연결 경로 · 해상도 · 초당 장수 · 전송량 (12-21 — 버벅일 때 어디가 문제인지 보이게)
                big["stat"].configure(text="%s · %s%d장/초 · %.1fMb/s" % (
                    vid.get("route") or "영상", "%dx%d · " % rs if rs else "", round(big["n_draw"] / dt), vid["bytes"] * 8 / dt / 1e6))
            else:
                big["stat"].configure(text="사진 %d장/초" % round(big["n_draw"] / dt))
            vid["bytes"] = 0
            big["n_draw"], big["n_t"] = 0, time.time()
        now, pid = time.time(), big["pid"]
        if not pid or now - big["chk"] < 0.25:             # 고화질(Moonlight)이 준비되면 그쪽으로 넘긴다
            return
        big["chk"] = now
        sw = MoonKeys.stream_window(pid)
        if sw and big.get("sw_pid") != pid:
            big["sw_pid"], big["sw_t"] = pid, now
        if sw and moon_video(pid) is False and now - big["sw_t"] < 12:
            return                                         # 창은 떴지만 첫 화면이 아직 — 넘기면 검은 화면 (큰 창 사진은 계속 받는다)
        if sw:                                             # Moonlight 가 화면을 받기 시작
            if not big["seen"]:
                big["seen"] = now
                send_focus(None)                           # 큰 사진 그만 — 게임 PC 회선을 고화질 혼자 쓰게 (같이 올리면 넘쳐서 흐려지고 끊김)
                big["req"] = 0
            elif now - big["seen"] > 0.25 and not big["btns"]:   # 끌기 도중엔 안 넘긴다 (0.4→0.25초: 조금이라도 빨리 고화질로)
                moon_show(pid)
                status.configure(text="고화질(Moonlight) 화면으로 넘어갔습니다")
                hold[0] = now + 5
        elif "moonlight" not in MoonKeys.proc_name(pid) or now - big.get("moon_t", now) > 30:
            if "moonlight" in MoonKeys.proc_name(pid):     # 30초가 지나도 화면이 안 옴 (페어링 안 됨 등) — 끄고 큰 창으로 계속
                try:
                    os.kill(pid, 9)
                except Exception:
                    pass
            with lock:
                a = next((x for x in st["agents"] if x["id"] == big["aid"]), None)
            if a and a.get("addr"):
                moon_failed.add(a["addr"])
            big["pid"] = None
            big["req"] = 0
            want_size(now=True)                            # 멈췄던 큰 사진 다시
            big["cap"].configure(fg="#ff8080", text="%s — 부드러운 화면(Moonlight)이 안 붙어 일반 화면으로 계속합니다" % big["name"])
            big["win"].title(big["cap"].cget("text"))      # 윗줄이 없으니 제목줄에

    loopm = {"t": 0.0, "gap": 0.0, "n": 0, "log": time.time()}

    def big_loop():
        now = time.time()
        if big["win"] and loopm["t"]:                      # 바둑판 일꾼이 멈칫하면 띠·클릭이 늦다 — 0.15초 넘게 막힌 적을 남긴다
            g = now - loopm["t"]
            if g > 0.15:
                loopm["n"] += 1
                loopm["gap"] = max(loopm["gap"], g)
            if now - loopm["log"] > 10 and loopm["n"]:
                log("바둑판 멈칫", "%d번 · 가장 긴 %.2f초 (10초 동안)" % (loopm["n"], loopm["gap"]))
                loopm.update(n=0, gap=0.0, log=now)
        loopm["t"] = now
        if mk.bq:                                          # 바둑판 위에서 ` — 바둑판 최소화
            mk.bq.clear()
            root.iconify()
            mk.hidden = True
        mk.big_open = bool(big["win"])
        while mk.rq:                                       # [바둑판 복귀]·[1:1 화면 복구] (12-15 사용자 '` 세 번째 누르면 다시 켜져야')
            what = mk.rq.popleft()
            mk.hidden = False
            if root.state() == "iconic":
                root.deiconify()
                root.after(50, lambda: (MoonKeys.force_front(int(root.wm_frame(), 16)), root.focus_force()))
            tgt = sel[0] or cfg.get("last_aid")
            if what == "reopen" and not big["win"] and tgt:
                log("단축키 1:1 화면 복구", tgt)
                root.after(120, lambda a=tgt: zoom(a))
            else:
                log("단축키 바둑판 복귀")
        if mk.hidden and root.state() != "iconic":         # 작업 표시줄로 직접 다시 띄움
            mk.hidden = False
        if not mk.board:
            try:
                mk.board = int(root.wm_frame(), 16)
            except Exception:
                pass
        while mk.q:                                        # Moonlight 화면에서 누른 단축키
            hot(mk.q.popleft(), "moon", True)
        big_tick()
        try:
            moon_cursor_tick()
        except Exception as ex:
            log("Moonlight 마우스 오류", repr(ex))
        try:
            tb_tick()
        except Exception as ex:
            log("단추 띠 오류", repr(ex))
        root.after(5 if big["win"] else 50, big_loop)     # 큰 창이 열려 있으면 새 화면이 오는 즉시 그린다

    def warm_loop():
        try:
            warm_tick()
        except Exception as e:
            log("미리 연결 오류", repr(e))
        root.after(300, warm_loop)

    def layout():
        for c in cells.values():
            c["frame"].destroy()
        cells.clear()
        with lock:
            agents = sorted(st["agents"], key=lambda a: (a["no"] or 9999, a["name"]))
            st["dirty"] = set(st["thumbs"])
        cols = max(1, int(cfg["cols"]))
        cw = max(120, grid.winfo_width() // cols - 8)
        rw, rh = (cfg.get("ratio") or [16, 9])[:2]
        ch = max(40, cw * int(rh) // max(1, int(rw)))
        for i, a in enumerate(agents):
            fr = tk.Frame(grid, bg="#000", highlightthickness=3, highlightbackground=tile_edge(a["id"]))
            fr.grid(row=i // cols, column=i % cols, padx=1, pady=1)
            blank = ImageTk.PhotoImage(Image.new("RGB", (cw, ch), "#000"))
            lbl = tk.Label(fr, image=blank, bg="#000", bd=0)
            lbl.pack()
            txt = ("%d " % a["no"] if a["no"] else "") + a["name"] + ("" if a["online"] else "  (끊김)")
            cap = tk.Label(fr, text=txt, bg="#000", fg="#fff" if a["online"] else "#888",
                           font=("맑은 고딕", 10, "bold"))
            cap.place(x=2, y=2)
            for w in (lbl, cap):                           # 칸의 다른 곳은 예전 그대로 (두 번 누르면 창이 열림)
                w.bind("<Enter>", lambda e, k=a["id"]: hover_enter(k))
                w.bind("<Leave>", lambda e: hover_leave())
                w.bind("<Button-1>", lambda e, k=a["id"]: tile_down(e, k))     # 그냥 누르기는 예전 그대로 · Ctrl·Shift·끌기 = 여러 PC 고르기
                w.bind("<B1-Motion>", tile_motion)
                w.bind("<ButtonRelease-1>", tile_up)
                w.bind("<Double-Button-1>", lambda e, k=a["id"]: None if cfg.get("one_click", False) or e.state & 5 else zoom_up(k))
                w.bind("<Button-3>", lambda e, k=a["id"]: pc_menu(e, k))
            cells[a["id"]] = {"frame": fr, "lbl": lbl, "photo": blank, "cw": cw, "ch": ch}
        spot_paint()                                       # 자리 단추의 '몇 대' 도 새 PC 목록으로

    ready = {}                                             # 뒤에서 풀고 칸 크기로 줄여 둔 작은 그림 — 바둑판(Tk)은 붙이기만

    def thumb_work():
        """작은 그림 풀기·줄이기를 바둑판 밖 일꾼이 — 예전엔 Tk 가 직접 해서 큰 창이 열려 있으면 0.2초에 2칸만 바꿨고,
        22대면 한 칸이 2초 넘게 늦었다 (12-14 사용자 '바둑판 움직임이 많이 느리다')."""
        import ctypes
        from ctypes import wintypes
        u_ = ctypes.windll.user32
        pid_ = wintypes.DWORD()
        nxt = 0.0
        while True:
            time.sleep(0.05)
            moon_ = False
            if opened:                                     # 고화질(Moonlight) 1:1 이 맨 앞에 있어도 같이
                u_.GetWindowThreadProcessId(u_.GetForegroundWindow(), ctypes.byref(pid_))
                moon_ = pid_.value in opened.values()
            if big["win"] or moon_:                                 # 1:1 큰 창을 보는 동안엔 뒤 바둑판 작은 그림을 3초에 한 번만 푼다 —
                if time.time() < nxt:                      # 1초 41장씩 같이 풀어 1:1 그리기가 밀리고 10초마다 0.1~0.18초 멈췄다 (12-14 측정)
                    continue
                nxt = time.time() + 3.0
            try:
                with lock:
                    todo = [(k, st["thumbs"][k]) for k in st["dirty"] if k in cells and k in st["thumbs"]]
                    st["dirty"].clear()
                for k, jpg in todo:
                    c = cells.get(k)
                    if not c:
                        continue
                    im = Image.open(io.BytesIO(jpg))
                    im.draft("RGB", (c["cw"], c["ch"]))
                    im = im.convert("RGB").resize((c["cw"], c["ch"]), Image.BILINEAR)   # 칸 비율에 꽉 (리모트티처럼)
                    with lock:
                        ready[k] = im
            except Exception as e:
                log("작은 그림 풀기 오류", repr(e)[:120])
    threading.Thread(target=thumb_work, daemon=True).start()

    def tick():
        t_ = time.time()                                   # 30초 통계: 붙이기 반복이 막힌 가장 긴 틈 (view_log_fwd)
        if st.get("tk_t"):
            st["tk_gap"] = max(st.get("tk_gap", 0.0), t_ - st["tk_t"])
        st["tk_t"] = t_
        w, h = grid.winfo_width(), grid.winfo_height()
        if (w, h) != (size[0], size[1]):
            size[0], size[1], size[2] = w, h, time.time()
        elif size[2] and time.time() - size[2] > 0.3:      # 창 크기가 멈춘 뒤에 다시 짠다
            size[2] = 0.0
            st["relayout"] = True
        if st["relayout"] and w > 50:
            st["relayout"] = False
            layout()
        with lock:                                         # 풀어 둔 것을 붙이기만 (장당 1ms 안팎) — 큰 창을 보는 동안엔 한 번에 8칸까지 (클릭·키가 안 늦게)
            todo = list(ready.items())[:8 if big["win"] else 64]
            for k, _ in todo:
                ready.pop(k, None)
            on = sum(1 for a in st["agents"] if a["online"])
            total = len(st["agents"])
        for k, im in todo:
            c = cells.get(k)
            if not c:
                continue
            if im.size != (c["cw"], c["ch"]):              # 그새 칸 크기가 바뀜 — 다시 풀게
                with lock:
                    st["dirty"].add(k)
                continue
            try:
                c["photo"] = ImageTk.PhotoImage(im)
                c["lbl"].configure(image=c["photo"])
                st["n_paste"] = st.get("n_paste", 0) + 1
            except Exception:
                pass
        if view["tab"] == "list" and time.time() - view["lst_t"] > 2:
            view["lst_t"] = time.time()
            refresh_list()
        if "spot_in" in st:                                 # 같은 아이디 바둑판에서 바꾼 자리 단추
            try:
                spot_recv(st.pop("spot_in"))
            except Exception as e:
                log("자리 단추 반영 오류", repr(e)[:120])
        if st.get("upd"):                                   # [모두 업데이트] 결과
            r, st["upd"] = st["upd"], None
            hold[0] = 0.0
            root.after(0, lambda: show_update(r))
        elif st.get("vupd"):                                # 결과를 보여준 다음 바둑판도 새 버전으로 다시 켠다
            code, st["vupd"] = st["vupd"], None
            status.configure(text="바둑판도 새 버전으로 다시 켭니다…")
            root.after(300, lambda: (warm_stop_quiet(), self_update(code)))
        if time.time() > hold[0]:                           # 두 번 누른 뒤 안내는 잠깐 남긴다
            status.configure(text="접속 %d대 / 등록 %d대%s   ·   중계 %s:%s   ·   %s" % (
                on, total, "   ·   고화질 준비 %d/%d" % (warm["ready"], warm["total"]) if cfg["warm"] else "",
                cfg["hub"], cfg["port"],
                "연결됨" if st["conn"] else "중계에 연결 안 됨 — 다시 시도 중"))
        root.after(100, tick)                              # 작은 그림이 1초 4장까지 오니 0.1초마다 붙인다

    threading.Thread(target=net, daemon=True).start()
    threading.Thread(target=view_log_fwd, args=(cfg, st, slock), daemon=True).start()
    threading.Thread(target=lambda: (av_quick(), gpu_ok()), daemon=True).start()   # 처음 열 때 불러오느라 0.13초 멈추지 않게 미리
    show_tab("grid")
    root.after(200, tick)
    root.after(30, big_loop)
    root.after(1500, warm_loop)
    if os.environ.get("MOONVIEW_TEST_OPEN"):                # 점검용: 그 PC 를 저절로 열어 보고 닫는다 (사람 손 없이 깜박임을 찍어 보려고)
        def _t_open():
            with lock:
                a = next((x for x in st["agents"] if x.get("addr") == os.environ["MOONVIEW_TEST_OPEN"]), None)
            if a:
                select(a["id"])
                zoom(a["id"])
            else:
                log("점검: 그 PC 없음")

        def _t_end():
            try:
                import ctypes
                px = None
                if big["win"]:
                    dc = ctypes.windll.user32.GetDC(ctypes.c_void_p(big["hwnd"]))
                    px = "%06x" % ctypes.windll.gdi32.GetPixel(ctypes.c_void_p(dc), big["W"] // 2, big["H"] // 2)
                    ctypes.windll.user32.ReleaseDC(ctypes.c_void_p(big["hwnd"]), ctypes.c_void_p(dc))
                vid_sum_log()
                log("점검 결과", "TCP 화면" if vid["live"] else "TCP 아님", vid["info"],
                    big["stat"].cget("text") if big["win"] else "-", "가운데 색", px, "그림칸", big.get("disp"))
            except Exception as e:
                log("점검 결과 오류", repr(e))
            for _p in opened.values():
                try:
                    os.kill(_p, 9)
                except Exception:
                    pass
            root.destroy()
        if os.environ.get("MOONVIEW_TEST_HOVER"):           # 마우스를 올려 미리 연결해 둔 상태에서 여는 것처럼
            def _t_hover():
                with lock:
                    a = next((x for x in st["agents"] if x.get("addr") == os.environ["MOONVIEW_TEST_OPEN"]), None)
                if a:
                    hover_go(a["id"])
            root.after(int(os.environ["MOONVIEW_TEST_HOVER"]), _t_hover)
        if os.environ.get("MOONVIEW_TEST_GHOST"):             # 안 보이는 점검: 키보드를 뺏지 않고(사용자가 치는 키가 게임 PC 로 가지 않게) 조작도 안 보냄
            root.attributes("-alpha", 0.0)
            tk.Misc.focus_force = tk.Misc.focus_set = lambda *_a, **_k: None
            MoonKeys.force_front = staticmethod(lambda *_a, **_k: None)
            if os.environ.get("MOONVIEW_TEST_NEXT"):           # 열고 나서 F8 (다음 PC) 처럼
                root.after(int(os.environ.get("MOONVIEW_TEST_AT", "6000")) + int(os.environ["MOONVIEW_TEST_NEXT"]),
                           lambda: hot(("next",), "big"))
            mk.set({}, True)
        root.after(int(os.environ.get("MOONVIEW_TEST_AT", "6000")), _t_open)
        root.after(int(os.environ.get("MOONVIEW_TEST_END", "30000")), _t_end)
    root.protocol("WM_DELETE_WINDOW", warm_stop)
    root.mainloop()


# ───────────────────────── 수신 PC 설치 ─────────────────────────
def run_setup(cfg):
    """수신 PC 에서 한 번만 — 번호·이름표를 묻고, 윈도우 켜질 때 자동 시작으로 등록한 뒤 바로 켠다."""
    import subprocess, winreg
    print("MoonView 수신 설치 — 이 PC 를 상황판에 올립니다")
    cfg["no"] = int(input("상황판 번호 (예: 4) : ").strip() or 0)
    cfg["name"] = input("이름표 (예: 리니지.no1 말섬10서버) : ").strip()
    with open(CFG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    pyw = sys.executable.replace("python.exe", "pythonw.exe")
    cmd = '"%s" "%s" agent' % (pyw, os.path.abspath(__file__))
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                        r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, "MoonViewAgent", 0, winreg.REG_SZ, cmd)
    subprocess.Popen([pyw, os.path.abspath(__file__), "agent"], cwd=HERE)
    print("끝 — 자동 시작 등록 + 지금 켰습니다. 상황판에 %s번으로 뜨는지 보세요." % cfg["no"])


def main():
    global ROLE
    args = sys.argv[1:]
    if args[:1] == ["amdfrl"]:                             # 수신이 따로 띄움 (AMD 최대 프레임)
        try:
            print(amd_frl(int(args[1])))
        except Exception as e:
            print("실패 %r" % e)
        return
    if not args or args[0] not in ("hub", "agent", "view", "setup", "guard", "check", "login", "client", "inp"):
        print(__doc__)
        return
    ROLE = args[0]
    cfg = load_cfg(make_token=(ROLE == "hub"))
    global APP_NAME
    APP_NAME = app_name(cfg)
    if ROLE == "check":                                    # 바탕화면 '문뷰 점검' (암호가 없어도 그걸 알려 준다)
        run_check(cfg)
        return
    if ROLE == "setup":
        if not cfg["token"]:
            print("moonview.json 에 암호(token)가 없습니다 — 받은 폴더를 통째로 복사했는지 확인하세요")
            return
        run_setup(cfg)
        return
    if ROLE in ("login", "client") and login_self_update():   # 옛 파일이면 최신으로 바꿔 다시 띄웠음
        return
    if ROLE == "login":                                    # 설치 때 뜨는 로그인 창: login manager | login client
        run_login(cfg, args[1] if args[1:2] in (["manager"], ["client"]) else "manager")
        return
    if ROLE in ("client", "view"):                         # 바로가기로 직접 켬 — 알림 영역 '종료' 로 꺼 둔 수신을 다시 켠다
        agent_off_clear()
    if ROLE == "client":                                   # 바탕화면 'Moon Viewer Client': 번호·이름 바꾸기 / 다시 로그인
        if run_login(cfg, "client_edit"):
            restart_agent()
        return
    if ROLE == "view" and cfg.get("acct_tok") and cfg.get("acct_auto") is False:   # 자동 로그인 끈 메인 PC: 로그인부터
        if not run_login(cfg, "main"):
            return
    if ROLE == "view" and cfg.get("acct_tok"):             # 계정 바둑판: 서버 PC 정보를 늘 새로 받는다
        acct_refresh(cfg)
        if not cfg["token"]:
            import tkinter as tk
            from tkinter import messagebox
            r_ = tk.Tk()
            r_.withdraw()
            messagebox.showinfo("Moon Viewer", "아직 바둑판에 붙은 PC 가 없습니다.\n바둑판에 띄울 PC 에 Moon Viewer Client 를 설치하세요.")
            r_.destroy()
            return
    for i in range(1, len(args) - 1, 2):                    # --name 값 --no 값 … (시험용)
        k = args[i].lstrip("-")
        if k in cfg:
            cfg[k] = type(DEFAULT[k])(args[i + 1])
    if not cfg["token"]:
        log("암호(token)가 비어 있다 — 중계 PC 의 moonview.json 에서 복사해 넣어야 한다")
        return
    if ROLE == "hub":
        import ctypes
        k_ = ctypes.windll.kernel32
        k_.CreateMutexW.restype = ctypes.c_void_p
        h_ = k_.CreateMutexW(None, True, "Local\\MoonViewHub")   # 중계는 하나만 (다시 켜기와 시작 프로그램이 겹쳐도)
        if h_ and k_.GetLastError() == 183 and k_.WaitForSingleObject(ctypes.c_void_p(h_), 8000) not in (0, 0x80):
            return
        try:                                               # 소리 없이 꺼지면 왜 꺼졌는지 남긴다
            import faulthandler
            faulthandler.enable(open(os.path.join(HERE, "moonview_hub_crash.log"), "a"))
        except Exception:
            pass
        try:
            Hub(cfg).serve()
        except BaseException:
            import traceback
            log("중계 오류로 꺼짐", traceback.format_exc())
            raise
    elif ROLE == "agent":
        run_agent(cfg)
    elif ROLE == "guard":
        run_guard(cfg, args[1:])
    elif ROLE == "inp":
        run_inp()
    else:
        try:                                               # 바둑판이 소리 없이 꺼지면 왜 꺼졌는지 남긴다
            import faulthandler
            faulthandler.enable(open(os.path.join(HERE, "moonview_view_crash.log"), "a"))
        except Exception:
            pass
        log("바둑판 시작", VERSION)
        sys_cursor_restore()                               # 지난번에 비정상으로 꺼졌어도 화살표는 원래대로
        try:
            run_view(cfg)
            log("바둑판 닫힘 (창을 닫음)")
        except BaseException:
            import traceback
            log("바둑판 오류로 꺼짐", traceback.format_exc())
            raise
        finally:
            sys_cursor_restore()


if __name__ == "__main__":
    main()
