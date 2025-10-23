import requests
import time

def crawl_104(keyword):
    headers = {
        'User-Agent': 'Mozilla/5.0',
        'Referer': f'https://www.104.com.tw/jobs/search/?keyword={keyword}'
    }

    results = []
    page = 1
    MAX_PAGE = 1
    while page <= MAX_PAGE:
        search_url = f'https://www.104.com.tw/jobs/search/list?keyword={keyword}&page={page}'
        res = requests.get(search_url, headers=headers)
        if res.status_code != 200:
            print(f"⚠️ 第 {page} 頁載入失敗")
            break

        data = res.json()
        jobs = data.get('data', {}).get('list', [])
        if not jobs:
            print(f"✅ 已讀取完所有頁面，共 {page - 1} 頁")
            break

        print(f"\n📄 第 {page} 頁，共 {len(jobs)} 筆職缺")
        for job in jobs:
# =============================================================================
#             print(job)
#             
#             {'jobType': '0', 'jobNo': '14744191',
#              'jobName': '前端工程師', 
#              'jobNameSnippet': "<em class='b-txt--highlight'>前端工程 師</em>",
#              'jobRole': '1', 'jobRo': '1', 'jobAddrNo': '6001001010',
#              'jobAddrNoDesc': '台北市內湖區', 'jobAddress': '瑞光 路258巷55-1號4樓',
#              'description': '負責公司平台之[[[前端]]]開發與介面設計實作，涵蓋元件開發、頁面串接、資料呈現等項目。 需熟悉 Vue 生態系與現代[[[前端]]]開發流程，並具備良好之跨部門溝通與使用者體驗設計能力。。\n\n【主要工作內容】\n     使用 Vue 3 + Nuxt 3架構開發[[[前端]]]應', 'descWithoutHighlight': '負責公司平台之前端開發與介面設計實作，涵蓋元件開發、頁面 串接、資料呈現等項目。需熟悉 Vue 生態系與現代前端開發流程，並具備良好之跨部門溝通與使用者體驗設計能力。。\n\n【主要工作 內容】\n     使用 Vue 3 + Nuxt 3架構開發前端應',
#              'optionEdu': '專科', 'period': '04',
#              'periodDesc': '3年以上',
#              'applyCnt': '00004',
#              'applyType': 1,
#              'applyDesc': '0~5人應徵',
#              'custNo': '130000000172082',
#              'custName': '悠由數據應用股份有限公司',
#              'coIndustry': '1008003006', 
#              'coIndustryDesc': '其他專業／科學及技術業',
#              'salaryLow': '0000000',
#              'salaryHigh': '0000000', 
#              'salaryDesc': '待遇面議', 's10': '10', 'appearDate': '20250923', 'appearDateDesc': '9/23', 
#              'optionZone': '0', 'isApply': '0', 'applyDate': '', 'userApplyCount': 0, 'isSave': '0', 
#              'descSnippet': "負責公司平台之<em class='b-txt--highlight'>前端</em>開發與介面設計實作，涵蓋元件開發、頁面串接、資料呈現等項目。需熟悉 Vue 生態系與現代<em class='b-txt--highlight'>前端</em>開發流程，並具備良好之跨部門溝通與使用者體驗設計能力。。\n\n【主要工作內容】\n     使用 Vue 3 + Nuxt 3架構開發<em class='b-txt--highlight'>前端</em>應",
#              'tags': {'emp': {'desc': '員工22人', 'param': '3'}},
#              'landmark': '',
#              'link': {
#                  'applyAnalyze': '//www.104.com.tw/jobs/apply/analysis/8s0ov?channel=104rpt&jobsource=apply_analyze',
#                  'job': '//www.104.com.tw/job/8s0ov?jobsource=n104bank2',
#                  'cust': '//www.104.com.tw/company/1a2x6blo36?jobsource=n104bank2'
#                  },
#              'jobsource': '',
#              'jobNameRaw': '前端工程師',
#              'custNameRaw': '悠由數據應用股份有限公司', 
#              'lon': '121.5743973', 'lat': '25.0746198', 
#              'remoteWorkType': 0,
#              'major': [],
#              'salaryType': '', 'dist': '', 'mrt': '', 'mrtDesc': '', 'hrBehaviorPR': 0.8392287182281732, 'interactionRecord': {'lastProcessedResumeAtTime': 1760491275, 'lastCustReplyTimestamp': None, 'nowTimestamp': 1760504511}}
#             
# =============================================================================
            job_no = job.get('jobNo')
            title = job.get('jobName')
            company = job.get('custName')
            jobLink = "https:" + job.get("link", {}).get("job", "")
            print("GGG= "+jobLink)
            
            # 抓取技能需求
            job_no = job.get('jobNo')
            detail_url = f"https://www.104.com.tw/job/ajax/content/{job_no}"
            detail_res = requests.get(detail_url, headers=headers)
            
            if detail_res.status_code == 200:
                detail_data = detail_res.json()
                skills_raw = detail_data.get('data', {}).get('condition', {}).get('specialty', [])
                skills = [s['description'] for s in skills_raw] if skills_raw else []
            else:
                skills = []

            print(f"職缺：{title}")
            print(f"公司：{company}")
            print(f"連結：{jobLink}")
            print(f"技能：{skills}")
            print('-' * 30)

            results.append({
                "source": "104",
                "title": title,
                "company": company,
                "jobLink": jobLink,
                "skills": skills
            })

            time.sleep(0.3)  # 避免請求過快

        page += 1
        time.sleep(0.5)

    return results
