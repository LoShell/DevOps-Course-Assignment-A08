# 协作约定

共同分支 a08/e10-e12；四人个人分支 a08/<学号>/e10-e12，PR目标共同分支；集成核验后共同分支PR到main。不得覆盖既有E7/E8-E10门禁。

E10个人测试建议 test_e10_<学号>.py；E11/E12建议 test_student_<学号>.py。核心lab.py/pipeline.py/server.py修改先协调。按本人文件逐项提交，work/data不入Git。操作手册在仓库外Lab，结果摘要与来源记录留仓库。

每人先提交源码固定SHA，再在Linux服务器新OUT实际运行。原始证据、源码归档、内部项目bundle、API日志、数据来源和哈希分别归档。纯文档补录无需重跑。
